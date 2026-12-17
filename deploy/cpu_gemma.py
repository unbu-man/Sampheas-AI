"""Memory-limited CPU inference for the pinned Gemma text tower and Round 2 adapter.

Use native Transformers Gemma layers. Map both original text shards and materialize
only the current decoder layer. Project the final state onto rubric options only.
"""
from hashlib import file_digest
from pathlib import Path
import json
import logging
import os
import threading
import time

import torch
from torch import nn
from safetensors import safe_open
from safetensors.torch import load_file
from transformers import AutoTokenizer
from transformers.models.gemma4.modeling_gemma4 import (
    Gemma4TextConfig, Gemma4TextModel, Gemma4TextRotaryEmbedding,
)

from deploy.adapter import ADAPTER_SHA256
from deploy.model import MODEL_ID, MODEL_REVISION

TEXT_SHARDS = {
    'model-00001-of-00003.safetensors': 'aa3e9d1e0443f9874260af4efbe8f0aa4c8fed25d41c9ca172e4c354d101c709',
    'model-00002-of-00003.safetensors': '7b8297ec746f4aadee8b920b27c0b0ddb9df1473007d844394a2e43d17aa79b9',
}
PREFIX = 'model.language_model.'


def verify(path, expected):
    with path.open('rb') as f:
        digest = file_digest(f, 'sha256').hexdigest()
    if digest != expected:
        raise ValueError(f'Unexpected checkpoint hash for {path.name}')
    print('Verified', path.name, digest, flush=True)


def unpack_nf4(tensors, name):
    """Reconstruct bitsandbytes double-quantized NF4 with the stored lookup tables."""
    meta = json.loads(bytes(tensors[name+'.quant_state.bitsandbytes__nf4'].tolist()))
    if meta['quant_type'] != 'nf4':
        raise ValueError('Expected NF4')
    scales = tensors[name+'.absmax'].flatten()
    nested = tensors[name+'.nested_absmax'].flatten().float()
    lookup = tensors[name+'.nested_quant_map'].float()
    scale = lookup[scales.long()] * nested.repeat_interleave(meta['nested_blocksize'])[:scales.numel()]
    scale.add_(meta['nested_offset'])
    values = tensors[name+'.quant_map'].float()
    data = tensors[name].flatten()
    # Decode both nibbles per lookup, in bounded chunks to avoid huge index tensors.
    x = torch.arange(256)
    pairs = torch.stack([values[x >> 4], values[x & 15]], dim=-1)
    out = torch.empty(meta['shape'], dtype=torch.float32)
    flat = out.view(-1)
    for i in range(0, data.numel(), 1024*1024):
        chunk = data[i:i+1024*1024]
        flat[2*i:2*(i+len(chunk))].copy_(pairs.index_select(0, chunk.long()).flatten())
    flat.view(-1,meta['blocksize']).mul_(scale[:, None])
    return out


class Weights:
    def __init__(self, root, adapter):
        cfg = json.loads((adapter/'adapter_config.json').read_text())
        if (cfg['revision'] != MODEL_REVISION or cfg['base_model_name_or_path'] != MODEL_ID
                or cfg['peft_type'] != 'LORA' or cfg.get('use_dora') or cfg.get('use_rslora')):
            raise ValueError('Unexpected adapter architecture')
        verify(adapter/'adapter_model.safetensors', ADAPTER_SHA256)
        self.lora = load_file(str(adapter/'adapter_model.safetensors'), device='cpu')
        self.scaling = cfg['lora_alpha']/cfg['r']
        self.targets = set(cfg['target_modules'])
        expected = {'base_model.model.'+name+'.lora_'+which+'.weight'
                    for name in self.targets for which in ['A', 'B']}
        if set(self.lora) != expected or len(self.targets) != 24:
            raise ValueError('Incomplete LoRA weights')
        self.tensors = {}
        self.files = []
        for name,digest in TEXT_SHARDS.items():
            path = root/name
            verify(path,digest)
            reader = safe_open(str(path), framework='pt',device='cpu')
            self.files.append(reader)
            for key in reader.keys():
                if key.startswith(PREFIX):
                    self.tensors[key] = reader.get_tensor(key)
        self.used = set()

    def get(self, suffix):
        name = PREFIX + suffix
        t = self.tensors[name]
        w = unpack_nf4(self.tensors,name) if t.dtype == torch.uint8 else t.float()
        module = name.removesuffix('.weight')
        if module in self.targets:
            key = 'base_model.model.'+module
            a,b = (self.lora[key+'.lora_'+k+'.weight'] for k in ('A','B'))
            w.addmm_(b.float(), a.float(), alpha=self.scaling)
            self.used.add(module)
        return w


class StreamLayer(nn.Module):
    def __init__(self, template, idx, weights):
        super().__init__()
        self.template = template
        self.idx = idx
        self.weights = weights

    def forward(self,*args,**kwargs):
        local = {name:self.weights.get(f'layers.{self.idx}.'+name)
                 for name in self.template.state_dict()}
        return torch.func.functional_call(self.template, local, args, kwargs, strict=True)


class CpuRubricModel:
    def __init__(self, root, adapter):
        torch.set_num_threads(min(os.cpu_count() or 2,4))
        self.lock = threading.Lock()
        self.weights = Weights(root, adapter)
        self.tokenizer = AutoTokenizer.from_pretrained(str(root),local_files_only=True)
        self.tokenizer.padding_side = 'left'
        cfg = Gemma4TextConfig(**json.loads((root/'config.json').read_text())['text_config'])
        cfg._attn_implementation='eager'
        self.model = self.build(cfg)
        self.calls = 0
        print('Fine-tuned Gemma ready on CPU', MODEL_REVISION, len(self.model.layers), 'layers', flush=True)

    def build(self,cfg):
        with torch.device('meta'):
            model=Gemma4TextModel(cfg)
        model.rotary_emb = Gemma4TextRotaryEmbedding(cfg)
        for name in ('embed_tokens', 'embed_tokens_per_layer'):
            emb=getattr(model,name)
            emb.weight=nn.Parameter(self.weights.tensors[PREFIX+name+'.weight'], requires_grad=False)
            emb.embed_scale=torch.tensor(emb.scalar_embed_scale)
        for name in ('per_layer_model_projection','per_layer_projection_norm','norm'):
            module=getattr(model,name)
            module.weight=nn.Parameter(self.weights.get(name+'.weight'),requires_grad=False)
        model.layers=nn.ModuleList([StreamLayer(layer,i,self.weights) for i,layer in enumerate(model.layers)])
        return model.eval()

    @torch.inference_mode()
    def _score(self,batch):
        rendered=[self.tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,
                                                        enable_thinking=False) for messages,_ in batch]
        inputs=self.tokenizer(rendered,padding=True,add_special_tokens=False,return_tensors='pt')
        ids=inputs.input_ids
        if ids.numel()>2500:
            if len(batch)>1:
                return [self._score([item])[0] for item in batch]
            raise ValueError('CPU context exceeds the memory budget')
        start=time.monotonic()
        self.weights.used.clear()
        print('Gemma CPU scoring',len(batch),'prompts',ids.numel(),'tokens',flush=True)
        # Cast the selected rows to FP32 before applying the embedding scales.
        def lookup(embedding):
            return nn.functional.embedding(ids,embedding.weight).float()*embedding.embed_scale
        strings=lookup(self.model.embed_tokens)
        ple=lookup(self.model.embed_tokens_per_layer).reshape(*ids.shape,len(self.model.layers),-1)
        state=self.model(inputs_embeds=strings,per_layer_inputs=ple,attention_mask=inputs.attention_mask,
                         use_cache=False).last_hidden_state[:,-1,:]
        if self.weights.used != self.weights.targets:
            raise RuntimeError('LoRA modules missing from the forward pass')
        results=[]
        for row,(_,options) in zip(state,batch,strict=True):
            option_ids={}
            for opt in options:
                for token in (opt, ' '+opt):
                    encoded=self.tokenizer.encode(token,add_special_tokens=False)
                    if len(encoded)==1:
                        option_ids[encoded[0]]=opt
            if not option_ids:
                raise ValueError('No representable rubric choices')
            projection=self.model.embed_tokens.weight[list(option_ids)].float()
            logits=projection @ row
            cap=self.model.config.final_logit_softcapping
            if cap:
                logits=(logits/cap).tanh()*cap
            if not torch.isfinite(logits).all():
                raise RuntimeError('Invalid CPU logits')
            results.append(list(option_ids.values())[logits.argmax().item()])
        self.calls+=1
        print('Completed CPU forward',self.calls,'| LoRA modules',len(self.weights.used),
              '| elapsed seconds', round(time.monotonic()-start,2),flush=True)
        return results

    def choose_batch(self,requests):
        with self.lock:
            return self._score(requests) if requests else []

    def generate_batch(self,conversations,**kwargs):
        # The app already has a correction fallback when free generation is unavailable.
        return [None]*len(conversations)
