"""Resolve the exact Gemma checkpoint used in the Khmer feedback evaluation."""
import json
from pathlib import Path


MODEL_ID = "unsloth/gemma-4-E4B-it-unsloth-bnb-4bit"
MODEL_REVISION = "6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2"
MODEL_FILES = ["*.safetensors", "*.json", "*.txt", "*.jinja", "*.model"]


def checkpoint_path(*, local_only):
    from huggingface_hub import snapshot_download

    path = Path(snapshot_download(
        MODEL_ID, revision=MODEL_REVISION, allow_patterns=MODEL_FILES,
        local_files_only=local_only,
    ))
    if path.name != MODEL_REVISION:
        raise RuntimeError(f"Wrong Gemma snapshot: {path.name}")
    config = json.loads((path / "config.json").read_text())
    quantization = config.get("quantization_config", {})
    if not (quantization.get("load_in_4bit") or quantization.get("_load_in_4bit")):
        raise RuntimeError("The pinned snapshot is missing the 4-bit model configuration.")
    index = path / "model.safetensors.index.json"
    weights = (set(json.loads(index.read_text())["weight_map"].values())
               if index.is_file() else {"model.safetensors"})
    if not weights or not all((path / name).is_file() for name in weights):
        raise RuntimeError("The pinned Gemma weight download is incomplete.")
    return path


if __name__ == "__main__":
    print(f"Checkpoint ready: {checkpoint_path(local_only=False)}", flush=True)
