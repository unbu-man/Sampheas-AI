# Sampheas-AI on Mac with Docker and Colab

See [training and error analysis](TRAINING.md) for the data splits, saved losses, evaluation limits and repairs.

Choose **local** for a fast interview with rules. Choose **colab** for the Round 2 Gemma adapter on a T4. Both serve the website from Docker Desktop on your Mac. You can run either one by itself. Neither starts training.

## 1. Open the project and check its files

In VS Code, open this folder, then choose Terminal > New Terminal. In Mac Terminal, use the following command for the original project.

```sh
cd "$HOME/Desktop/Sampheas_AI_Khmer_QA_Combined_Clean"
```

If you downloaded the portable ZIP, extract it first. Use the folder containing demo.py and compose.yaml. For example, if you extracted it in Downloads, use this command instead.

```sh
cd "$HOME/Downloads/Sampheas-Docker-Colab"
```

Start Docker Desktop and wait for the engine to start. The host launcher uses standard Python 3.10+ libraries. The container has Python 3.12 and builds the web app.

```sh
open -a Docker
docker info --format '{{.ServerVersion}}'
python3 demo.py check
python3 demo.py scores
```

The check verifies the adapter hash, base revision, data split, frozen benchmark and Compose configuration. It prepares a temporary Colab upload locally. The scores command reads existing judgments. It never starts a T4.

## 2. Try Docker locally

```sh
python3 demo.py local
python3 demo.py test
open 'http://127.0.0.1:8765/?mode=practice'
```

The local command runs `docker compose up -d --build --wait`. The test sends a synthetic warehouse typo, checks the question order, then tests a separate Khmer behavioral reply through local rules. It does not assess feedback quality.

Type **បុគ្លលិកឃាំ្លង**. Expect Warehouse Assistant and four questions in order, one general, one behavioral and two technical. Answer in Khmer. Inspect the grader label under each answer.

```sh
curl -fsS http://127.0.0.1:8765/api/runtime | python3 -m json.tool
docker compose ps
docker compose exec -T web ls -lh /app/docs
python3 demo.py logs
```

Press Ctrl-C to leave the log view. Look for `action=feedback`, `source=rules` and `transport=local`. To stop the local app, run the following.

```sh
python3 demo.py stop
```

## 3. Use the fine-tuned Gemma checkpoint

Use a signed-in Google Colab CLI and a Google account with available T4 quota. The installed CLI here is google-colab-cli 0.8.0. If the command is missing and uv is installed, run `uv tool install google-colab-cli==0.8.0` and reopen Terminal. Follow the CLI's own browser sign-in prompts. Keep private codes and tokens out of the project.

**Terminal 1** starts a dedicated T4. It may take several minutes to load. The launcher uploads the interview code, practice bank and Round 2 adapter to a temporary Colab runtime. Colab downloads the pinned 4-bit base model. It does not mount Drive. Use synthetic replies because guided text answers and question IDs go to Colab.

```sh
colab version
colab sessions
python3 demo.py colab
```

Leave that terminal open. Wait for the ready message on port 8766. **Terminal 2** should be opened in the same project folder.

```sh
open 'http://127.0.0.1:8766/?mode=practice'
curl -fsS http://127.0.0.1:8766/api/runtime | python3 -m json.tool
python3 demo.py verify
docker compose -p sampheas-colab logs --tail 40 -f web
```

In the mock interview settings choose the Colab grader. The verification command sends one synthetic answer through the running container. It requires a Gemma response and matching adapter hash. Expect `Grader: gemma | Route: colab` and a PASS line. A connected header alone proves only that the service is configured. A response with `source=rules` and `transport=colab` used rules on the remote side. Job matching, chatbot and voice paths stay local in this configuration.

Press Ctrl-C in Terminal 2 to leave logs. Press Ctrl-C in **Terminal 1** to stop the bridge and release its T4. It also stops after 15 minutes without interview requests. Check `colab sessions` after a crash. If needed, stop only the session created for this demo using its actual name.

```sh
colab sessions
# Replace the example below with the exact name printed by the CLI.
colab stop --session sampheas-live-EXAMPLE
```

For a single automated model check instead of an interactive demo, use `python3 demo.py self-test`. It requests a separate T4, tests one response and shuts down. Avoid running this while the interactive demo is open.

## 4. Follow the processing and training workflow

1. The interview app reads curated questions from output/sampheas_dataset_v2 and output/sampheas_dataset_v3 plus Markdown in output/sampheas_dataset_v3_expansion/practice. The three voice_*.psv files under sampheas_ai expand the bank to 510 career-specific questions. Docker builds /app/interview.sqlite from the practice data. The older million-row CSV is separate.
2. Read [the behavioral examples](output/gemma_round2/Khmer-training.md). The Round 2 feedback split has 72 training, 6 validation and 7 test examples. The check command compares the JSON files with the embedded worker data and verifies split separation after normalization. Changing JSON alone will not change that frozen training worker.
3. The training job starts from the pinned Gemma base and fits a new LoRA adapter for two epochs. It checks validation loss every nine optimizer updates. It compares base and tuned replies on seven held-out cases. [The training notebook](output/gemma_round2/Gemma-T4-Round-2.ipynb) preserves the earlier run. Its default RUN_AGAIN=False displays saved evidence.
4. The 170-case comparison is a separate benchmark. It uses the **original Round 2 checkpoint and frozen code** even if you ran train first. It never substitutes a new adapter automatically. Test a new checkpoint separately before promoting it.

### Optional T4 jobs

These commands allocate separate T4 sessions and use GPU quota. Stop the live demo first. Choose the job you actually need. A new training run is unnecessary for a demo.

```sh
# Reproduce the training recipe and download a new adapter, metrics and loss plot.
python3 demo.py train
```

```sh
# Run 170 paired cases on the frozen checkpoint and save the raw answers.
python3 demo.py evaluate
```

Each job uses colab new, exec, upload, download and stop. Keep Terminal open. The launcher writes to a unique directory under output/runs and attempts to stop only the session it created. A disconnect may leave partial files or an active session. Check `colab sessions`. Colab storage is temporary.

```sh
open output/runs
open output/gemma_round2/gemma-feedback-training-validation-loss.png
open output/holdout170/Sampheas-AI-170-report.html
open output/pdf/Inside-Sampheas-AI.pdf
open output/inside-sampheas/Inside-Sampheas.html
```

Those file links show the **previous** run. A new train directory contains feedback-results.json, gemma-feedback-adapter and the new PNG. A successful evaluate directory has results.jsonl with 340 rows, one result per method per case. Use [the scoring rules](output/holdout170/scoring.md) to review new outputs. The CLI checks completeness and never assigns old judgments to new text. Use [the evaluation notebook](output/holdout170/Sampheas-AI-170.ipynb) to explore the original scores in Colab. Its optional final cell accepts output/holdout170/bundle.zip on a fresh T4.

## 5. Save and review examples

The PDF, walkthrough and this guide are inside the Docker image at /app/docs. To copy them back into a new local folder while local mode is running, use the following commands.

```sh
mkdir -p saved-docs
docker compose cp web:/app/docs/. ./saved-docs/
```

Only opted-in feedback goes into the local review volume. In a mock interview, choose Helpful or Incorrect, consent and share for review. For a reviewer code on the local app, run the following.

```sh
docker compose exec -T web python -m sampheas_ai.learning
open 'http://127.0.0.1:8765/?mode=review'
```

On the Colab-backed app, use `docker compose -p sampheas-colab exec -T web python -m sampheas_ai.learning` and open the review page on port 8766. Keep the reviewer code private. Redact and approve examples before exporting. The review volume survives ordinary shutdown. Avoid `down -v` because it can remove review data. Exports do not retrain the model.

## Troubleshooting

- **No configuration file provided** means the shell cannot find compose.yaml. Return to step 1. The Python launcher resolves its own project folder.
- **Docker cannot connect** means Docker Desktop may still be starting. Wait for docker info to succeed.
- **No T4 available** means the real model demo cannot start. Use local mode for testing the UI, then try Colab later.
- **Port already in use** means a prior app may be running. Check docker compose ls and stop only your own previous demo. Port 8765 is local and 8766 is the bridge.
- **Changed split or adapter** means the checkpoint or training data differs from the archived run. Use a clean copy of the ZIP to reproduce it.
