# @title Verify the T4 and load the frozen checkpoint
from pathlib import Path
import os
import subprocess
import sys

root = Path("/content/sampheas170")
root.mkdir(exist_ok=True)
gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True).strip()
assert "T4" in gpu, f"Expected Colab T4, got {gpu}"
print(gpu,flush=True)
model_id = "unsloth/gemma-4-E4B-it-unsloth-bnb-4bit"
revision = "6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2"
if not (root / "snapshot.txt").is_file():
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.24.0", "bitsandbytes", "accelerate", "peft==0.21.3","fastapi==0.137.1"], check=True)
    from huggingface_hub import snapshot_download
    os.environ["HF_HUB_DOWNLOAD_TIMEOUT"] = "120"
    snapshot = snapshot_download(model_id, revision=revision, token=False, max_workers=4,
        allow_patterns=["*.safetensors", "*.json", "*.txt", "*.jinja", "*.model"])
    (root / "snapshot.txt").write_text(snapshot)
else:
    snapshot = (root / "snapshot.txt").read_text().strip()
assert Path(snapshot).name == revision
print(gpu, model_id, revision, flush=True)
import subprocess,sys
from importlib.metadata import version, PackageNotFoundError
from packaging.version import Version
try:
 if Version(version("torchao"))<Version("0.16.0"):
    subprocess.run([sys.executable,"-m","pip","uninstall","-y","torchao"],check=True)
except PackageNotFoundError: pass
