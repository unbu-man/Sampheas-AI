"""Start the demo and load Gemma before accepting traffic in GPU mode."""
import os

import uvicorn


def main():
    if os.getenv("SAMPHEAS_CPU_GEMMA") == "1":
        from sampheas_ai.rubric_feedback import configured_rubric_feedback
        if os.getenv("SAMPHEAS_COLAB_QUEUE") or os.getenv("SAMPHEAS_REQUIRE_GEMMA") == "1":
            raise RuntimeError("CPU mode requires a dedicated container")
        if configured_rubric_feedback() is None:
            raise RuntimeError("The CPU interview checkpoint was not loaded")
    if os.getenv("SAMPHEAS_REQUIRE_GEMMA") == "1":
        import torch

        from deploy.model import checkpoint_path
        from sampheas_ai.rubric_feedback import configured_rubric_feedback

        if not torch.cuda.is_available():
            raise RuntimeError("The Gemma container requires an NVIDIA GPU exposed to Docker.")
        os.environ["SAMPHEAS_CHAT_MODEL_PATH"] = str(checkpoint_path(local_only=True))
        if configured_rubric_feedback() is None:
            raise RuntimeError("The configured Gemma checkpoint did not load.")
        from deploy.adapter import activate
        from sampheas_ai.chat_model import configured_generator
        activate(configured_generator(), configured_rubric_feedback(), os.environ["SAMPHEAS_ADAPTER_PATH"])
        from deploy.adapter import ADAPTER_SHA256
        from deploy.model import MODEL_ID, MODEL_REVISION
        configured_rubric_feedback().checkpoint = {
            "model": MODEL_ID, "revision": MODEL_REVISION, "adapter_sha256": ADAPTER_SHA256,
            "device": torch.cuda.get_device_name(0),
        }
        print("Gemma is ready for Khmer interview feedback.", flush=True)

    uvicorn.run("sampheas_ai.web:app", host="0.0.0.0", port=8765)


if __name__ == "__main__":
    main()
