# Sampheas-AI on Docker

## Mac or CPU

Start Docker Desktop. Double-click `start-sampheas.command` or run it with `sh` and the full file path from any folder. The launcher uses the Compose file beside it. Keep the entire extracted project together.

Open http://127.0.0.1:8765 in your browser. Enter a Khmer career such as **បុគ្គលិកឃ្លាំង** and answer the first question. CPU mode uses the career matcher, guide and rules with the feedback review.

To start manually from the directory containing this document, run

```sh
docker compose -f compose.yaml up -d --build --wait
docker compose -f compose.yaml ps
docker compose -f compose.yaml logs --tail 60 web
```

To stop the demo from that folder, run `docker compose -f compose.yaml down`. The launcher's project name is `sampheas_ai_khmer_qa_combined_clean`. If you used the launcher in a renamed folder, add `-p sampheas_ai_khmer_qa_combined_clean` after `docker compose` for these commands.

If Compose says it found no configuration, use the launcher or give `-f` the full path to `compose.yaml`. An evaluation-only archive does not contain the full web app. Port 8765 is local only.

## NVIDIA GPU on Linux

The Gemma evaluation uses CUDA. Use a Linux NVIDIA host with Docker GPU support and space for the image and model. In the same project folder, stop any CPU demo occupying port 8765 first. Run

```sh
docker compose -f compose.yaml -f compose.gpu.yaml build web
docker compose -f compose.yaml -f compose.gpu.yaml up -d
docker compose -f compose.yaml -f compose.gpu.yaml logs -f checkpoint web
```

The checkpoint service downloads the pinned 4-bit Gemma base to a Docker volume. The web service verifies the included Round 2 feedback adapter checksum at build and startup. Look for "Feedback adapter ready" and "Gemma is ready" before testing. The adapter is disabled during chat generation. The GPU service fails startup if the model is unavailable. The CPU demo does not load Gemma.

Stop with `docker compose -f compose.yaml -f compose.gpu.yaml down`. The cached base model stays in the volume.

## Four screenshots for a Docker model deployment

Confirm the assignment wording. If it requires **inference inside Docker**, use the Linux NVIDIA setup above. On a Mac with the Colab launcher, Docker runs the web app and SQLite, and Colab runs the model. Label that setup as a hybrid deployment. A successful remote answer cannot demonstrate local GPU inference.

After starting the GPU deployment, open a terminal in the project folder on the GPU host. Set the Compose files for this shell.

```sh
export COMPOSE_FILE=compose.yaml:compose.gpu.yaml
```

1. **Running service and GPU**. Capture `docker compose ps -a` and `docker compose exec -T web nvidia-smi` together. The web service should be healthy and the GPU visible inside it. The checkpoint download job should exit successfully.
2. **Loaded model and fine-tuned adapter**. Capture `docker compose logs --tail 60 checkpoint web`. Show the base checkpoint revision, “Feedback adapter ready” with the adapter hash and “Gemma is ready”. If the startup lines have scrolled away, run the command without the tail limit.
3. **Verified local inference**. Capture the full command and the PASS result from `docker compose exec -T web python -m deploy.check_model --require-local-gpu`. The check verifies local CUDA, the pinned weights and adapter, the local model route and an actual Gemma verdict. It rejects Colab or rules-only results. Look for `remote_interview` set to false, `Grader: gemma` and `Route: gpu`.
4. **Khmer interview**. Open the app on the GPU host at http://127.0.0.1:8765 or use your private connection to that host. Select **Gemma · Local GPU** and show a question, an anonymized Khmer answer, and the feedback marked **Fine-tuned Gemma + rules · Local GPU** with elapsed time. A rules fallback does not show a Gemma verdict.

Keep review codes, personal information and credentials out of screenshots. If the assignment separately requires proof of fine-tuning, add the original Gemma training notebook with the recorded training and validation losses and adapter save step. This deployment runs inference. The notebook shows where the adapter was trained.

## Embedded SQLite database

Rebuilding creates the SQLite file inside the image from the project's question banks, reviewed examples, guide and feedback rules. FastAPI opens the file read-only. No database service, cloud account or access key is needed. Career choices, question lists, exact chatbot answers and interview rubrics are selected with SQL. The chatbot ranks related questions in memory using an index built from the SQLite guide. The database contains no sessions, candidate replies or microphone recordings.

Check [the active runtime](http://127.0.0.1:8765/api/runtime) to see the loaded catalog counts and interview mode. CPU mode reports `rules`. GPU mode reports `gemma_and_rules` when available. Certain requests can use a rule even with Gemma loaded. Follow `docker compose logs -f --tail 50 web` to see the database operation, row count, elapsed milliseconds and feedback source. Log entries exclude the candidate's text. GET /api/practice/catalog is a periodic health check.

For local development outside Docker, run these commands from the project root in a Python environment with requirements-web.txt installed. Use a new database path when rebuilding.

```sh
python -m sampheas_ai.catalog_db ./interview.sqlite
SAMPHEAS_CATALOG=./interview.sqlite python -m deploy.run_web
```

With no SAMPHEAS_CATALOG setting, local scripts retain the original file-based mode. The database is embedded. Docker still runs the web process on the host. Nothing is deployed to a public URL.

## Choose how to grade an answer

In **Mock interview**, open **Settings** to choose a **Feedback** mode and read the Colab privacy reminder. You can switch during the same interview. The new choice applies to your next answer. A new page load restores the service default.

- **Local rules · Fast** keeps the answer on this device and skips model calls. This is the default at port 8765 on the Mac.
- **Gemma · Colab T4** sends each submitted practice answer and question ID to the temporary Colab session. This is the default on port 8766. The local page on port 8765 can also use it while the launcher runs. If Colab is offline, your draft stays in the box. Switch to local rules or start the launcher and send again.
- **Gemma · Local GPU** appears on the GPU deployment. Model inference runs on the GPU host.

Each reply shows the actual grader and browser round-trip time. **Rules fallback · via Colab T4** means the answer went to Colab and the rules produced the verdict. The timing includes transfer and waiting. Career matching and question selection stay local. These controls only change text mock-interview grading.

In the Mac demo, the Docker image contains the website, backend and catalog. The Colab launcher transfers the Round 2 adapter and downloads the base on the T4. The measured base weight files total 10,954,819,340 bytes. The adapter is 3,808,152 bytes. Docker Desktop reports local container memory, while the GPU memory is on Colab.

## Test the fine-tuned checkpoint on a Mac

The regular http://127.0.0.1:8765 demo defaults to local rules. A Mac can use a Docker web app with a temporary Colab T4 for the interview model. No public tunnel or separate database service is required. This uses Colab GPU quota. A signed-in Colab CLI, a T4 allocation, Python 3.12 and Docker Desktop are needed.

For one synthetic test, run this command from the project folder.

```sh
python3 -m deploy.colab_demo --self-test
```

For an interactive session instead, run

```sh
python3 -m deploy.colab_demo
```

Wait for the ready message. Open [the Colab-backed demo](http://127.0.0.1:8766), select Mock interview, choose a job and submit a practice answer. The header identifies the available model. The label on each answer identifies the grader used. A rules-only correction can occur even when Gemma is loaded. The chatbot and voice demo stay local with this option.

The host runs the Colab CLI. The container uses a temporary local folder to send the question ID and candidate answer to the host. The launcher transfers that data to your temporary Colab kernel. Only use synthetic answers. Do not submit real personal or confidential information. A failed remote call shows an error. The launcher stops the temporary app and T4 on Control-C or 15 minutes without an interview request. If the launcher crashes or loses connectivity, check the session in the Colab CLI and stop it if needed.

The base is `unsloth/gemma-4-E4B-it-unsloth-bnb-4bit` at revision `6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2`. The small Round 2 adapter is loaded over that base for interview grading. The [runtime endpoint](http://127.0.0.1:8766/api/runtime) gives the checkpoint identity. To test an already running GPU container on a Linux NVIDIA host, run `docker compose exec -T web python -m deploy.check_model`. It exits with a failure in rules-only mode. These commands run inference without further training.

## Review Khmer mock-interview feedback

The two local web services share one SQLite review queue. The regular app is at [localhost:8765](http://127.0.0.1:8765/?mode=practice). The [T4 interview](http://127.0.0.1:8766/?mode=practice) is available while the optional Colab launcher is running. Use a new tab after upgrading the app to load the new buttons. An older tab can keep showing earlier replies, but answers from before the update cannot be imported automatically.

### Share an example

1. Start a text mock interview, choose a career and answer a question. Use practice data and leave out personal information.
2. Choose **Helpful** or **Incorrect** under the feedback. If it missed something, choose a reason and optionally leave a note in Khmer.
3. Decide whether to allow local storage for review and possible future training. Check the box and click **Share for review**. Look for **Shared for review**. You may continue the interview without sharing.
4. **Withdraw** removes that example from the queue and future exports while the original turn is available. This cannot retract a file that someone already downloaded. The original submission window is 24 hours.

The interview sends the answer to the configured grader to produce feedback. T4 mode sends the question ID and answer to Colab for this step. Saving an example to the local review queue is a separate choice. The chatbot and voice flows do not collect ratings.

### Review and export

Run this command in the project folder to print a one-hour reviewer code.

```sh
docker compose exec -T web python -m sampheas_ai.learning
```

Open [Review](http://127.0.0.1:8765/?mode=review) and enter the code. Each new code expires the previous one. Lock the dashboard before handing the computer to someone else. The code and queue stay in memory in the open reviewer screen and are cleared on leaving it. Protect Docker access on this computer.

- Check the original response, grade source, issue and note. Compare against the reference. Redact personal information from the training copy of the answer and feedback. Reject examples that cannot be used safely.
- Write corrected feedback in Khmer for an incorrect result. Confirm that each credited step has support in the answer. Do not repeat steps the candidate already gave. Confirm the checkbox and choose **Approve example** or **Reject**. Use **Reopen for review** to remove an approval from future exports.
- **Export approved** downloads a UTF-8 JSON array with the seven fields used by the Round 2 feedback dataset. Only the reviewed candidate text and reviewed feedback enter the export. Candidate notes, rejected examples and pending examples stay out. The original opt-in content remains local for review, including rejected rows, until removed. Keep the export private.
- Before another training round, check for overlap with prior validation and test examples, group by question family, and review class and career balance. The export does not start training, alter the existing split or update the active checkpoint.

The writable file is `/reviews/interviews.sqlite` inside the named Docker volume `sampheas-interview-reviews`. The read-only catalog remains at `/app/interview.sqlite`. Restarting or recreating the container preserves the queue. Avoid deleting the volume or using `docker compose down -v` if you want to keep it. The two Compose projects use the same named volume, so Docker may report that it was created by the other project. Set the same `SAMPHEAS_REVIEWS_VOLUME` on both launchers if you choose a different name.
