"""Build and verify a Khmer vocabulary extension for the benchmarked Gemma 4 checkpoint."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copyfile


MODEL_ID = "unsloth/gemma-4-E4B-it-unsloth-bnb-4bit"
MODEL_REVISION = "6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2"
KHMER = re.compile(r"[\u1780-\u17ff]")
TERMS = """
ការងារ ការផ្ទៀងផ្ទាត់ ការបញ្ជាទិញ ការលក់ ការអនុញ្ញាត កាលបរិច្ឆេទ កម្មវិធី
ករណី កំហុស កែតម្រូវ ក្រដាស ក្រុមការងារ ក្រាហ្វ គម្រោង កំណត់ត្រា
ចំណាយ ចំណុច ចម្លើយ ចូលចិត្ត ច្បាស់ ឆ្លើយ ឆ្លើយតប ជំហាន ជូនដំណឹង
ជ្រើស ជួរដេក ដូចគ្នា ដូចម្តេច ដោះស្រាយ តម្លៃ តួលេខ ត្រឹមត្រូវ ត្រួតពិនិត្យ
ទិន្នន័យ ទំនិញ ទាក់ទង ទទួលខុសត្រូវ ធ្លាប់ ឯកសារ បញ្ហា បញ្ជាក់ បញ្ជី
បញ្ជីត្រួតពិនិត្យ បញ្ជាទិញ បន្ទាប់ បន្ថែម ប៉ុន្មាន បុគ្គលិក បទពិសោធន៍
បេក្ខជន ប្រាប់ ប្រៀបធៀប ប្រភព ប្រមូល ប្រើប្រាស់ ពិនិត្យ ព័ត៌មាន ពាក់ព័ន្ធ
ផ្ទៀងផ្ទាត់ ផ្ដល់មតិ ផ្ញើ ផែនការ ភ្លាម ភាពត្រឹមត្រូវ ម្ដងទៀត មូលហេតុ
យ៉ាងដូចម្តេច រក្សា រកឃើញ រង់ចាំ របាយការណ៍ របៀប រៀបចំ រៀបរាប់ លទ្ធផល
វិក្កយបត្រ វិក្កយបត្រដើម វិភាគ សំណួរ សម្រេច សម្រេចចិត្ត សម្គាល់ សរសេរ
សាលា ស្ថានភាព ស្តុក សង្ខេប សម្ងាត់ អតិថិជន អត្រា អ្នកទទួលខុសត្រូវ
អ្នកប្រើ អ្នកប្រើប្រាស់ អនុញ្ញាត ឧទាហរណ៍ ភាសាខ្មែរ ខ្វះ ថ្មី ខុសគ្នា
ធ្វើឱ្យ ជួយឱ្យ ម្ចាស់ឯកសារ បើកឡើងវិញ ពាក្យសម្ងាត់ ប្រាក់ខែ ត្រួតពិនិត្យឡើងវិញ
""".split()


def read_split(path, split):
    with gzip.open(path, "rt", encoding="utf-8") as source:
        rows = [json.loads(line) for line in source]
    if not rows or any(row["split"] != split for row in rows):
        raise ValueError(f"Expected only {split} rows in {path}.")
    return rows


def select_terms(tokenizer, rows, limit):
    candidates = []
    vocabulary = tokenizer.get_vocab()
    for term in set(TERMS):
        if term in vocabulary:
            continue
        pieces = tokenizer.encode(term, add_special_tokens=False).ids
        if len(pieces) < 2 or tokenizer.decode(pieces, skip_special_tokens=False) != term:
            continue
        occurrences = Counter()
        for row in rows:
            count = sum(row[field].count(term) for field in ("question", "answer"))
            if count:
                occurrences[row["scenario_family"]] += count
        if len(occurrences) >= 2:
            candidates.append({
                "term": term, "base_ids": pieces, "training_families": len(occurrences),
                "training_occurrences": sum(occurrences.values()),
            })
    candidates.sort(key=lambda item: (-item["training_families"], -len(item["base_ids"]), item["term"]))
    return candidates[:limit]


def measure(base, expanded, rows):
    texts = [row[field] for row in rows for field in ("question", "answer")]
    old = base.encode_batch(texts, add_special_tokens=False)
    new = expanded.encode_batch(texts, add_special_tokens=False)
    for text, original, revised in zip(texts, old, new):
        original_text = base.decode(original.ids, skip_special_tokens=False)
        if expanded.decode(revised.ids, skip_special_tokens=False) != original_text:
            raise ValueError(f"Expanded tokenizer altered decoded text: {text!r}")
    before = sum(len(item.ids) for item in old)
    after = sum(len(item.ids) for item in new)
    return {
        "rows": len(rows), "texts": len(texts), "before": before, "after": after,
        "reduction_pct": round(100 * (before - after) / before, 2),
    }


def build_extension(base_path, data_path, destination, limit):
    from tokenizers import AddedToken, Tokenizer

    base_file = base_path / "tokenizer.json"
    base = Tokenizer.from_file(str(base_file))
    expanded = Tokenizer.from_file(str(base_file))
    vocabulary = base.get_vocab()
    size = len(vocabulary)
    config = json.loads((base_path / "config.json").read_text(encoding="utf-8"))
    text_config = config["text_config"]
    if config["model_type"] != "gemma4" or any(text_config[key] != size for key in (
        "vocab_size", "vocab_size_per_layer_input",
    )):
        raise ValueError("Tokenizer and Gemma 4 checkpoint configuration do not match.")

    train = read_split(data_path / "train.jsonl.gz", "train")
    entries = select_terms(base, train, limit)
    if not entries:
        raise ValueError("No new Khmer terms met the training-split criteria.")
    if expanded.add_tokens([AddedToken(entry["term"], normalized=False) for entry in entries]) != len(entries):
        raise ValueError("Some candidate tokens were already present.")

    full_vocab = expanded.get_vocab()
    if any(full_vocab[token] != token_id for token, token_id in vocabulary.items()):
        raise ValueError("An original token ID changed.")
    for index, entry in enumerate(entries, start=size):
        entry["id"] = expanded.token_to_id(entry["term"])
        if entry["id"] != index or expanded.encode(entry["term"], add_special_tokens=False).ids != [index]:
            raise ValueError(f"New token could not be encoded as one token: {entry['term']}")
    if base.encode("Excel, SQL and UTF-8.", add_special_tokens=False).ids != expanded.encode(
        "Excel, SQL and UTF-8.", add_special_tokens=False,
    ).ids:
        raise ValueError("Non-Khmer control text changed.")

    measurements = {"train": measure(base, expanded, train)}
    for split in ("validation", "test"):
        measurements[split] = measure(base, expanded, read_split(data_path / f"{split}.jsonl.gz", split))
    spec = {
        "model": MODEL_ID, "revision": MODEL_REVISION,
        "base_tokenizer_sha256": sha256(base_file.read_bytes()).hexdigest(),
        "vocab_before": size, "vocab_after": len(full_vocab),
        "khmer_before": sum(bool(KHMER.search(token)) for token in vocabulary),
        "khmer_after": sum(bool(KHMER.search(token)) for token in full_vocab),
        "added_tokens": entries, "tokenization": measurements,
    }
    destination.mkdir(parents=True, exist_ok=True)
    expanded.save(str(destination / "tokenizer.json"))
    for name in ("tokenizer_config.json", "chat_template.jinja"):
        copyfile(base_path / name, destination / name)
    (destination / "extension.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return spec


def extend_model(model, spec):
    """Resize the checkpoint and initialize the new rows from their original subtokens."""
    import torch
    from transformers import PreTrainedModel

    old_size = spec["vocab_before"]
    size = spec["vocab_after"]
    config = model.config.get_text_config()
    if model.config.model_type != "gemma4" or config.vocab_size != old_size:
        raise ValueError("The vocabulary extension does not match this Gemma checkpoint.")
    per_layer = model.get_per_layer_input_embeddings()
    device = per_layer.weight.device
    if device.type == "cuda":
        # Stage the old per-layer table on the host so a T4 holds only one copy at a time.
        per_layer.cpu()
        PreTrainedModel.resize_token_embeddings(model, size, mean_resizing=False)
        torch.cuda.synchronize(device)
        torch.cuda.empty_cache()
        weight = torch.empty((size, per_layer.embedding_dim), device=device, dtype=per_layer.weight.dtype)
        with torch.no_grad():
            weight[:old_size].copy_(per_layer.weight)
        per_layer.weight = torch.nn.Parameter(weight, requires_grad=per_layer.weight.requires_grad)
        per_layer.num_embeddings = size
        per_layer.to(device)
        config.vocab_size_per_layer_input = size
    else:
        model.resize_token_embeddings(size, mean_resizing=False)
    token_weight = model.get_input_embeddings().weight
    per_layer_weight = model.get_per_layer_input_embeddings().weight
    head = model.get_output_embeddings().weight
    if (
        any(weight.shape[0] != size for weight in (token_weight, per_layer_weight, head))
        or config.vocab_size_per_layer_input != size
        or head is not token_weight
    ):
        raise RuntimeError("Gemma did not resize the text embeddings, per-layer embeddings, and tied output together.")
    with torch.no_grad():
        for weight in (token_weight, per_layer_weight):
            for entry in spec["added_tokens"]:
                indices = torch.tensor(entry["base_ids"], device=weight.device)
                weight[entry["id"]].copy_(weight.index_select(0, indices).float().mean(dim=0))
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, default=64)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    result = build_extension(args.base, args.dataset, args.output, args.limit)
    print(json.dumps({key: value for key, value in result.items() if key != "added_tokens"}, indent=2))


if __name__ == "__main__":
    main()
