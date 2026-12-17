"""Load the feedback adapter once. Serialize chat and grading on one GPU."""
from hashlib import sha256
from pathlib import Path

ADAPTER_SHA256 = '3909d48edbcc125360496cdd60d4a8bb620dd0a21ea90d33f64902236e51f035'


class BaseChat:
    def __init__(self, backend):
        self.backend = backend

    def generate_batch(self, conversations, thinking=True, max_new_tokens=None):
        # Same lock as the grader's choose_batch and generate_batch.
        with self.backend.lock, self.backend.model.disable_adapter():
            return self.backend._generate_batch(conversations, thinking, max_new_tokens)


def activate(generator, grader, folder):
    from peft import PeftModel
    backend = grader.backend
    if backend is not generator.backend:
        raise RuntimeError('Expected a shared local Gemma backend.')
    path = Path(folder)
    digest = sha256((path/'adapter_model.safetensors').read_bytes()).hexdigest()
    if digest != ADAPTER_SHA256:
        raise RuntimeError('Unexpected feedback adapter checkpoint.')
    backend.model = PeftModel.from_pretrained(backend.model, str(path), is_trainable=False).eval()
    if backend.model.active_adapters != ['default']:
        raise RuntimeError('Feedback adapter did not activate.')
    generator.backend = BaseChat(backend)
    print('Feedback adapter ready', digest, flush=True)
