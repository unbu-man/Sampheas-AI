# Sampheas-AI · Khmer interview practice

Practice a job interview in Khmer, get feedback on your answer, or ask the chatbot for an example. The full interview has 510 questions across 17 careers.

**First time here?** Follow steps 1–3 for the text demo. You only need Git, Docker with Compose, and internet access for the first build. Docker installs Python and Node inside the image and builds the interview database from the included files. You can skip the original CSV, model downloads, API keys, GPU and training for this demo.

| What you want to try | Where to start | How it works |
| --- | --- | --- |
| Chatbot and text interview | [Docker quick start](#1-clone-the-private-repository) · port 8765 | Saved Khmer examples and local feedback rules |
| Fine-tuned Gemma feedback | [Docker and Colab](#optional-fine-tuned-gemma-on-colab) · port 8766 | Docker serves the app. Colab T4 runs Gemma with the Round 2 adapter. |
| Speaking and listening | [Khmer voice interview](#khmer-voice-interview) · port 8767 | Local speech models and feedback rules |
| Training and evaluation | [Training guide](TRAINING.md) | Data splits, training loss, evaluation and error analysis |

## 1. Clone the private repository

Ask the owner of `unbu-man/Sampheas-AI` for collaborator access. Accept the invitation and sign in to GitHub with that same account. Check that you can open [the repository](https://github.com/unbu-man/Sampheas-AI) before cloning.

Install [Git](https://git-scm.com/downloads) and [Docker Desktop](https://www.docker.com/products/docker-desktop/) or use Docker Engine with Compose on Linux. Start Docker and wait until it is ready. Open Terminal on macOS or Linux, or PowerShell on Windows. Run the following from the folder where you keep projects.

```sh
git clone https://github.com/unbu-man/Sampheas-AI.git
cd Sampheas-AI
docker compose version
docker info
```

If Git requests authentication, use your own GitHub sign-in through your credential manager. GitHub Desktop users can choose **File → Clone Repository**, select `unbu-man/Sampheas-AI`, then open a terminal in the cloned folder. The default `main` branch contains the complete demo.

## 2. Start the app

Run these commands in the directory containing `compose.yaml`, `Dockerfile` and `demo.py`. Use this same directory for all commands below.

```sh
docker compose up --build -d --wait
docker compose ps
```

Wait for the **web** service to show **healthy**. Open [Mock interview](http://127.0.0.1:8765/?mode=practice) in your browser. The header should show **Local rules**. If you see a different mode, choose **Settings → Feedback → Local rules · Fast**.

## 3. Check both features in Khmer

1. In **Mock interview**, send `ផ្នែកឃ្លាំង`. The interviewer should recognize Warehouse Assistant and ask the first of four questions. Answer the question you see in Khmer. Check that feedback appears, then click **Next question**. The order is general, behavioral, technical and technical. The actual questions vary.
2. Open [Chatbot](http://127.0.0.1:8765/?mode=assistant). Send `អ្នកវិភាគទិន្នន័យកម្រិតដំបូង`. Once it recognizes Junior Data Analyst, paste the question below. You should receive a Khmer sample answer about a project using Excel and SQL.

> សូមណែនាំខ្លួនបន្តិច ហើយប្រាប់ពីបទពិសោធន៍ដែលពាក់ព័ន្ធនឹងការវិភាគទិន្នន័យ។

For a quick diagnostic, open [the runtime status](http://127.0.0.1:8765/api/runtime). The standard Docker build reports `storage` as `sqlite`, `interview` as `rules`, 17 roles and 513 questions. That count includes three shared prompts outside the 510 career-specific questions. If you have Python 3.11 or 3.12 installed, `python3 demo.py test` also checks a misspelled job title and a feedback response. Expect `PASS local rules and Khmer feedback route`. On Windows you can use `py` in place of `python3` for that check.

## Stop, restart or update

| Task | Command from the project folder |
| --- | --- |
| Watch requests while clicking in the app | `docker compose logs -f --tail 40 web` |
| Leave the log view | Press **Ctrl+C**. The detached app keeps running. |
| Stop the app and retain the local review database | `docker compose down` |
| Start again without code changes | `docker compose up -d --wait` |
| Get the latest code on a clean clone | `git pull --ff-only` then `docker compose up --build -d --wait` |

Review examples you choose to share stay in a local Docker volume. Avoid `docker compose down -v` if you need to keep them. See [review and export commands](COMMANDS.md) for details.

## If startup fails

| What you see | What to do |
| --- | --- |
| Repository not found or authentication failed | Check the invitation, GitHub account and repository URL. Never put credentials in the clone URL or source files. |
| No configuration file provided | Run `pwd` and `ls`. Open the folder that contains `compose.yaml`. After a normal clone the folder is called `Sampheas-AI`. |
| Cannot connect to the Docker daemon | Start Docker Desktop or the Docker service and wait until `docker info` shows a server. |
| Unknown flag `--wait` | Run `docker compose up --build -d`, then check `docker compose ps` until the service is healthy. |
| Port 8765 is already in use | Create a file named `.env` beside `compose.yaml` with the line `SAMPHEAS_PORT=8875`. Run step 2 again and use [port 8875](http://127.0.0.1:8875/?mode=practice). The Python smoke test uses the default port unless the same variable is exported in your shell. |
| Container exits or stays unhealthy | Run `docker compose logs --tail 100 web`. Check the first error, fix it, then repeat step 2. |
| Gemma offline or no T4 available | Use the local demo on port 8765 and choose **Local rules · Fast**. |

## Optional fine-tuned Gemma on Colab

Use macOS or Linux with Docker running, Python 3.11 or 3.12, [uv](https://docs.astral.sh/uv/), and your own Google account with available Colab T4 quota. This mode sends guided interview answers and question IDs to your Colab runtime. Use practice answers only. The adapter is included. The temporary Colab runtime downloads the base checkpoint.

If you need the Colab CLI, run `uv tool install google-colab-cli==0.8.0`. Reopen the terminal in the project folder if `colab` is missing from your PATH. In **terminal 1**, run the following and complete Google's sign-in prompts when requested.

```sh
colab version
colab sessions
python3 demo.py check
python3 demo.py colab
```

Keep terminal 1 open. Wait for the ready message on port 8766. Open the [Gemma mock interview](http://127.0.0.1:8766/?mode=practice) and select **Settings → Feedback → Gemma · Colab T4**. In **terminal 2**, open the same project folder and run the model check.

```sh
python3 demo.py verify
```

Look for `Grader: gemma | Route: colab` and a PASS line. Press **Ctrl+C** in terminal 1 to stop the bridge and release the T4. See [Docker and Colab commands](COMMANDS.md) for session recovery and logs.

## Khmer voice interview

Use a separate local server for the microphone. The following steps use a macOS or Linux shell with Python 3.12, Node.js 22 with npm, FFmpeg and curl on your PATH. Run them in the cloned project folder. The first setup downloads the speech models. If you already created `.venv-web` for development, reuse it.

```sh
python3.12 -m venv .venv-web
. .venv-web/bin/activate
npm --prefix web ci
python -m pip install -r requirements-voice.txt
mkdir -p .voice-models/krama
krama_url='https://huggingface.co/Nukthean/krama-asr-khmer-onnx/resolve/6dda576'
curl -fL "$krama_url/vocab.json" -o .voice-models/krama/vocab.json
curl -fL "$krama_url/logmel_params.npz" -o .voice-models/krama/logmel_params.npz
curl -fL "$krama_url/encoder.int8.onnx" -o .voice-models/krama/encoder.int8.onnx.part &&
  mv .voice-models/krama/encoder.int8.onnx.part .voice-models/krama/encoder.int8.onnx
curl -fL 'https://huggingface.co/sengtha/khmer-tts-female-v2/resolve/c6fde51/khmer_tts_v3.onnx' -o .voice-models/khmer_tts_v3.onnx
curl -fL 'https://huggingface.co/sengtha/khmer-tts-female-v2/resolve/c6fde51/tts_meta.json' -o .voice-models/tts_meta.json
python demo.py voice
```

Wait for the server to start. Open [Voice interview](http://127.0.0.1:8767/?mode=voice), select **Full interview**, click **Start conversation** and allow the microphone. Say your job title in Khmer, confirm it, and answer the spoken question. Enable **Review transcripts before replying** before starting if you want to catch speech errors. Use **Ctrl+C** to stop. On later visits, run `python3 demo.py voice` from the project folder.

Audio goes to the local FastAPI server, which processes it in memory and discards it. The browser keeps the latest review and a separate list of question IDs. Use **Clear saved review** to remove the review.

<details>
<summary>Voice question rotation, transcript review and automated speech checks</summary>

For **Full interview**, say your job title in Khmer and confirm it. Each of the 17 careers has 30 Khmer questions. The interviewer randomly selects from eight general, eight behavioral and fourteen technical questions. A typical session asks one general question, one behavioral question and two technical questions. The final two uninterrupted sessions have one technical question each. Ending early leaves unasked questions in the pool.

The browser remembers which questions it showed for each career. After 30 it starts a new cycle and avoids the last four questions in the first session. A different browser, site address or cleared site data starts a separate history. If browser storage is disabled, history only lasts for the current page.

The interviewer checks the transcript for evidence of specific steps. It can ask one follow-up about an unconfirmed point, then reviews both replies together. Complete answers move on directly. Speech errors can cause a step to be missed. Check any suggested wording before sending. **Use original transcript** restores the earlier recognition. The review keeps the original text alongside the answer you sent. The short Junior Data Analyst scenarios stay separate from this rotation.

[Browse the 510 questions and sample answers](output/voice30/Sampheas-510-Questions.md) · [View follow-up tests and speech errors](output/voice30/test-report.md)

Run these from the project folder with the local voice dependencies installed. The speech checks generate synthetic audio on first use and reuse it on later runs.

```sh
.venv-web/bin/python -B -m unittest discover -s tests
.venv-web/bin/python -B output/voice30/audio_check.py
.venv-web/bin/python -B output/voice30/audio_check.py --alternate
.venv-web/bin/python -B output/voice30/audio_check.py --behavioral
```

Turn on **Review transcripts before replying** before starting if you want to check or edit the transcript after each turn. Each spoken answer can be up to 30 seconds. The browser saves the latest interview review as each transcript arrives. **Original transcript** always shows what the recognizer returned, even if you edit your answer before submitting. Use **Clear saved review** to remove it.

For a Khmer-speaker test, leave transcript review off and answer in your own words. In **Interview review**, rate whether each original transcript captured your meaning and whether the follow-up asked for a useful detail you hadn’t already covered. Use **Copy test results** before starting your next interview if you want to share the questions, original transcripts, and ratings.

For the missing-sales interview, the recognizer checks unclear source terms against the audio and a short accounting vocabulary. It can recover **វិក្កយបត្រដើម** (“original invoices”) when that term scores better than other possible sources.

Transcription uses [Krama Khmer ASR INT8](https://huggingface.co/Nukthean/krama-asr-khmer-onnx), released under Apache-2.0. Existing installs can fall back to [iAny's Khmer Whisper model](https://huggingface.co/sengtha/whisper-base-khmer) until the Krama files are available. Question audio uses [iAny's Khmer VITS voice](https://huggingface.co/sengtha/khmer-tts-female-v2). The iAny checkpoints are released under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with credit to DDD-Cambodia.

</details>

## Development and other deployment options

### Linux GPU in Docker

Use the following commands on a Linux host with an NVIDIA GPU, Docker Compose and the NVIDIA Container Toolkit.

```sh
docker compose -f compose.yaml -f compose.gpu.yaml build web
docker compose -f compose.yaml -f compose.gpu.yaml up --pull never -d
docker compose -f compose.yaml -f compose.gpu.yaml logs -f checkpoint web
```

The `checkpoint` service downloads `unsloth/gemma-4-E4B-it-unsloth-bnb-4bit` at revision `6f10b2aa522ba471321d8246fd71a3dfa8c5b9a2`. Compose stores the snapshot in a named volume and starts the web server after the checkpoint service succeeds. The web server loads that revision offline before accepting requests. This is the Gemma checkpoint used for the Colab T4 feedback evaluation with the repaired project rubrics.

On a Mac, run `docker compose up --build -d` for the CPU demo with rules-based interview feedback. Open [Sampheas-AI](http://127.0.0.1:8765/) in either setup. The Docker setup covers the text demo. Follow the [voice setup](#khmer-voice-interview) above when running the speech tools locally.

Use `docker compose down` for CPU or `docker compose -f compose.yaml -f compose.gpu.yaml down` for GPU to stop the demo. The next GPU start reuses the downloaded weights. See the [Compose GPU setup](https://docs.docker.com/compose/how-tos/gpu-support/) and [Docker Desktop GPU support](https://docs.docker.com/desktop/features/gpu/).

### Local Python and React

Stop the local Docker demo first to free port 8765. With Python 3.12 and Node.js 22 installed, run these commands from the project folder.

```sh
python3.12 -m venv .venv-web
. .venv-web/bin/activate
python -m pip install -r requirements-web.txt
npm --prefix web ci
npm --prefix web run build
python -m uvicorn sampheas_ai.web:app --host 127.0.0.1 --port 8765
```

Press **Ctrl+C** to stop the server. With the virtual environment active, run `python -m unittest discover -s tests -v` to check the backend.

Open [the local demo](http://127.0.0.1:8765/) to start a **Mock interview**. Tell Sampheas-AI in Khmer what job you are preparing for. You can enter a short department name such as ផ្នែកឃ្លាំង. The interviewer confirms the role and asks four questions one at a time, starting with a general question and a workplace scenario, then two technical questions. General feedback acknowledges the candidate's specific strengths and suggests a next step or a delivery tip. Technical feedback compares the reply with the question's rubric and opens the reference answer after submission. Read the feedback and use **Next question** when ready. The full interview draws on 510 role-specific questions across 17 careers. Three legacy shared prompts sit outside this rotation. The V3 validation and held-out questions stay separate for evaluation.

In [Chatbot](http://127.0.0.1:8765/?mode=assistant), type the role you are preparing for, then pick a suggested question or write your own. Expand **Reference questions** to see the sources.

To use Gemma for general, behavioral, and technical feedback in the guided text mock interview, set `SAMPHEAS_PRACTICE_GEMMA=1` with one of the local Gemma backends below and restart Uvicorn. The grader selects from fixed verdict and excerpt labels. It redirects unrelated replies, can ask the candidate to keep an otherwise relevant reply focused, and checks a proposed contradiction before issuing a correction. Rubric items with exact results can require those results in the evidence. Known errors receive an explicit rule correction. The rules provide fallback feedback if Gemma is unavailable or no supported assessment can be made.

The default demo runs on CPU and uses the Markdown interview guide to return exact or related sample answers. To enable generation through llama.cpp, run a local server with a Gemma 4 Instruct GGUF checkpoint and the `sampheas-gemma` model alias, then set `SAMPHEAS_CHAT_SERVER_URL` to its loopback address before starting Uvicorn. A CUDA host can instead install PyTorch, Transformers, Accelerate, and bitsandbytes, then set `SAMPHEAS_CHAT_MODEL_PATH` to a local pre-quantized Gemma 4 checkpoint. Text practice progress stays in the current page. Submitted review examples can be saved in SQLite for later approval. After editing the React source, run the build command again and refresh the browser.

Gemma generation drafts an answer, checks that it covers the question, and renders it in Khmer. The draft and review use topic-specific checks when the question matches a supported scenario. Set `SAMPHEAS_CHAT_SCENARIOS=0` to use the previous reviewed prompt, or `SAMPHEAS_CHAT_REVIEW=0` to use the original two-call prompt.

The default scenario selection uses the question's subject and requested action. Interview notes go to the confidential-disclosure checklist, and document restoration and file access have separate checks. Set `SAMPHEAS_CHAT_SCENARIO_ROUTING=0 SAMPHEAS_CHAT_SCENARIO_DETAILS=1` to use the previous detailed checklist for comparison.

For matching questions, Gemma's prompt asks for a safe substitute when a real interview recording cannot be shared and a practical test that verifies a saved edit is still present after reopening the file. Set `SAMPHEAS_CHAT_SCENARIO_COMPLETION=0` to use the preceding routed checklist.

Set `SAMPHEAS_CHAT_SCENARIO_APPROVAL_DATES=1` to try the file approval and date-format revision. It suggests asking an authorized editor to make a time-sensitive change while the owner reviews the access request. For date conversions, it keeps raw dates and source identifiers, writes confirmed dates to a separate ISO field, and flags ambiguous rows for verification.

Set `SAMPHEAS_CHAT_FINAL_REVIEW=1` to have Gemma check its final Khmer answer against the question and fill in missing requested details. To reproduce the paired evaluation settings, enable the file approval and date-format revision as well.

With the file approval and date-format revision enabled, set `SAMPHEAS_CHAT_FILE_WORKFLOW=1` to use the reviewed Khmer procedure for urgent file edits that are still waiting for owner approval.

Set `SAMPHEAS_RETRIEVAL_MODE=guarded` to try the experimental search. It keeps strong question matches in the selected career. Otherwise, it searches sample answers and coaching points using related Khmer phrases, then gives the model one matching example with its coaching points. The original search remains the default because it scored higher on the 20-question Colab comparison.

Set `SAMPHEAS_VERIFIED_EXAMPLES=1` to supply a matching worked example from `sampheas_ai/knowledge/verified-interview-examples.md`. The guide covers date interpretation, calculations, SQL, and multi-step interview scenarios. The assistant uses the example to guide the method and keeps the user's own facts in the question.

Set `SAMPHEAS_VERIFIED_PROCEDURES=1` to use checked Khmer procedures for matching questions. These procedures calculate supported date formats and confirmed means, preserve unknown amounts, and specify the evidence, responsible person, and follow-up for supported workplace scenarios. Enable both settings to reproduce the revised benchmark configuration.

## Khmer interview evaluation · 14 December 2026

The updated system passed 155 of 170 synthetic content checks (91.2%) across 17 careers. The previous code passed 133 of the same cases (78.2%). Three passing chatbot replies included Thai script. Excluding them gives 152/170 (89.4%). The Round 2 checkpoint stayed fixed.

[Compare the 170 cases](output/holdout170/Sampheas-AI-170-report.html) · [Open the notebook](output/holdout170/Sampheas-AI-170.ipynb) · [Inspect the evidence](output/holdout170/)

## Dataset preparation

| Check | Result |
| --- | ---: |
| Input CSV files | 10 |
| Input rows | 1,000,000 |
| Rows standardized for Unicode or whitespace | 0 |
| Duplicate rows, questions, or answers removed | 0 |
| Missing or invalid rows removed | 0 |
| Retained rows | 1,000,000 |
| Sampled arithmetic expressions that passed | 6,620 |

These figures describe the original million-row CSV. The Gemma feedback run used a separate 72-example training split. The source archive contains synthetic scenario variants. Many prompts share a skill, question structure, or way to calculate the answer. The checks cover file structure, missing fields, Khmer text, normalized duplicates, and a sample of arithmetic. Natural Khmer, factual quality, and how much variety the examples provide still need human review. The files contain the same Q&A data in two formats.

The merged CSV contains role, question and answer columns.

## Khmer mock interview feedback

The [V3 Khmer interview expansion](output/sampheas_dataset_v3_expansion/README.md) adds 50 practice scenarios across five careers and reserves 10 scenarios with a scoring key for evaluation.

Open `ai.ipynb` from the project folder and run Section 11 directly to practice. Choose a career and question type, enter your Khmer answer, then read the feedback before continuing.

You can also run a practice question in a terminal and enter your answer when prompted.

```sh
python3 -m sampheas_ai.feedback DA-007
```

The earlier V2 notebook can call `sampheas_ai.feedback.assess_answer(question_id, answer)` with the ID of the question it showed. The response includes Khmer coaching and excerpts from the candidate's answer. It uses the 30 questions in `output/sampheas_dataset_v2/interview_questions.csv` and does not require Colab or a GPU. A phrase the rules did not recognize is marked unconfirmed.

Run the regression checks from the local Python environment described in the development section.

[Architecture walkthrough](output/pdf/Inside-Sampheas-AI.pdf) · [Training and evaluation](TRAINING.md) · [Browse the 510 questions](output/voice30/Sampheas-510-Questions.md)
