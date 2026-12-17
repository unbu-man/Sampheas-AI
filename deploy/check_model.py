"""Test the running API. Exit nonzero for rules-only responses."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from deploy.model import MODEL_REVISION, MODEL_ID
from deploy.adapter import ADAPTER_SHA256


def api(route, data=None):
    request = Request('http://127.0.0.1:8765/api/'+route,
                      data=json.dumps(data).encode() if data else None,
                      headers={'Content-Type':'application/json'})
    with urlopen(request, timeout=1800 if os.getenv("SAMPHEAS_CPU_GEMMA") == "1" else 210) as response:
        return json.load(response)


def verify_local_gpu(runtime):
    if runtime.get('remote_interview') is not False or os.getenv('SAMPHEAS_COLAB_QUEUE'):
        raise SystemExit('This service routes to Colab. It cannot prove in-container inference.')
    if os.getenv('SAMPHEAS_REQUIRE_GEMMA') != '1':
        raise SystemExit('The local GPU image is required. This service does not require Gemma.')
    from deploy.model import checkpoint_path
    import torch
    if not torch.cuda.is_available():
        raise SystemExit('No local CUDA device visible to this container.')
    device = torch.cuda.get_device_name(0)
    if device != runtime['checkpoint']['device']:
        raise SystemExit('The container GPU and API GPU do not match.')
    folder = checkpoint_path(local_only=True)
    adapter = Path(os.environ['SAMPHEAS_ADAPTER_PATH']) / 'adapter_model.safetensors'
    if sha256(adapter.read_bytes()).hexdigest() != ADAPTER_SHA256:
        raise SystemExit('Local feedback adapter checksum mismatch.')
    print('Local GPU:',device,'| Local model:',folder,'| Adapter:',adapter,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-local-gpu', action='store_true',
                        help='Reject Colab and verify local CUDA, model files and grading route.')
    parser.add_argument('--require-local-cpu', action='store_true',
                        help='Verify a CPU-only Docker model pass without Colab.')
    args = parser.parse_args()
    runtime = api('runtime')
    print(json.dumps(runtime,ensure_ascii=False),flush=True)
    if args.require_local_gpu:
        verify_local_gpu(runtime)
    if args.require_local_cpu:
        if (runtime.get('remote_interview') is not False or os.getenv('SAMPHEAS_COLAB_QUEUE')
                or os.getenv('SAMPHEAS_CPU_GEMMA') != '1' or not Path('/.dockerenv').exists()
                or runtime.get('checkpoint', {}).get('device') != 'Docker CPU'):
            raise SystemExit('A local CPU model in Docker is required.')
        adapter = Path(os.environ['SAMPHEAS_ADAPTER_PATH']) / 'adapter_model.safetensors'
        if sha256(adapter.read_bytes()).hexdigest() != ADAPTER_SHA256:
            raise SystemExit('Adapter mismatch')
    checkpoint = runtime.get('checkpoint') or {}
    if checkpoint.get('adapter_sha256') != ADAPTER_SHA256 or checkpoint.get('revision') != MODEL_REVISION or checkpoint.get('model') != MODEL_ID:
        raise SystemExit('No verified fine-tuned checkpoint on this endpoint. Rules-only mode cannot pass this test.')
    reply = api('practice/turn', dict(question_id='V3-DA-003',
                answer='SELECT p.* FROM products p WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.product_id=p.product_id);',
                allow_follow_up=False, feedback_mode='gpu' if args.require_local_gpu else
                'cpu' if args.require_local_cpu else 'auto'))
    print('Feedback:',reply['feedback'],flush=True)
    if reply.get('feedback_source') != 'gemma' or reply.get('adapter_sha256') != ADAPTER_SHA256:
        raise SystemExit('No adapter-backed verdict for the test reply. Check model logs.')
    if args.require_local_gpu and (reply.get('feedback_transport') != 'gpu' or reply.get('device') != checkpoint['device']):
        raise SystemExit('The response does not confirm local GPU inference.')
    if args.require_local_cpu:
        after = api('runtime')['cpu_forward_passes']
        if (reply.get('feedback_transport') != 'cpu' or reply.get('device') != 'Docker CPU'
                or after <= runtime['cpu_forward_passes']):
            raise SystemExit('No verified local Gemma CPU forward pass.')
        print('Verified Docker CPU forward passes:', after - runtime['cpu_forward_passes'])
    print('Grader:',reply['feedback_source'],'| Route:',reply.get('feedback_transport'),flush=True)
    print('PASS: guided interview used the verified Gemma adapter on',checkpoint['device'],flush=True)


if __name__=='__main__':
    main()
