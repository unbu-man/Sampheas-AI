# Sampheas-AI | Docker CPU demo on the Mac

Run the following from the folder containing `compose.mac-cpu.yaml`. The terminal command `docker compose up` by itself starts the existing rules demo. Use this separate Compose file for the trained text interview.

## Load the project

Start Docker Desktop. For the first download, use Python 3.11 or newer, curl, and enough disk space for 10.64 GB of text weights plus the Docker build. If the verified files are already present, skip the download.

```sh
python3 -u output/mac-cpu/fetch.py
```

The downloader resumes partial ranges from the same directory. Do not start it twice. It checks the two weight files against the published SHA-256 hashes. For an extracted copy on the same Mac, reuse the existing folder with this optional setting before running Compose.

```sh
export SAMPHEAS_CPU_WEIGHTS_DIR="$HOME/Desktop/Sampheas_AI_Khmer_QA_Combined_Clean/output/mac-cpu/weights"
```

## Start and test

```sh
docker volume create sampheas-interview-reviews
docker compose -f compose.mac-cpu.yaml up --build -d --wait --wait-timeout 1200
docker compose -f compose.mac-cpu.yaml ps
docker compose -f compose.mac-cpu.yaml exec -T web python -m deploy.check_model --require-local-cpu
```

Open [Mock interview](http://127.0.0.1:8767/?mode=practice). Select **Gemma · Docker CPU** and enter **អ្នកវិភាគទិន្នន័យកម្រិតដំបូង**. Answer the displayed question in Khmer. Check the label on the feedback. A local rules result or a rules fallback does not confirm a Gemma verdict. Only text mock interview grading uses the CPU model. The website, catalog and rules also run inside Docker.

Watch the model start, verify the files and score a reply with

```sh
docker compose -f compose.mac-cpu.yaml logs -f --tail 40 web
```

The review buttons share the same opt-in SQLite volume as the earlier demos. Stop the CPU service without removing any stored reviews or model files with

```sh
docker compose -f compose.mac-cpu.yaml down
```

## What runs in Docker

The container uses Linux ARM64 PyTorch and the text tower of the pinned 4-bit Gemma model. A read-only mount supplies the two original text shards. Startup verifies both base shards and the Round 2 LoRA adapter. A CPU forward pass loads one of 42 layers at a time and applies all 24 learned attention updates. The CPU computes only the permitted rubric token scores using FP32 arithmetic. Rules format the observed evidence into Khmer feedback. When an open-ended correction is needed, this CPU mode uses reference text. Long prompts can fall back to rules to protect the limited memory budget. This is inference only.

The first startup needs time to check the model files. If it fails, inspect the logs before restarting. A missing or mismatched checkpoint cannot pass the CPU verification command. No Colab session, NVIDIA driver, or cloud account is needed for inference.
