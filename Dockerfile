FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/index.html ./
COPY web/src ./src
RUN npm run build

FROM python:3.12-slim-bookworm AS web-cpu
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN groupadd --gid 10001 sampheas && useradd --uid 10001 --gid 10001 --create-home sampheas
COPY requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt
COPY sampheas_ai ./sampheas_ai
COPY output/sampheas_dataset_v2/interview_questions.csv ./output/sampheas_dataset_v2/interview_questions.csv
COPY output/sampheas_dataset_v3/interview_questions.csv ./output/sampheas_dataset_v3/interview_questions.csv
COPY output/sampheas_dataset_v3_expansion/practice ./output/sampheas_dataset_v3_expansion/practice
RUN python -m sampheas_ai.catalog_db /app/interview.sqlite && chmod 0444 /app/interview.sqlite
RUN install -d -m 0700 -o 10001 -g 10001 /reviews && touch /reviews/.initialized && chown 10001:10001 /reviews/.initialized
ENV SAMPHEAS_CATALOG=/app/interview.sqlite SAMPHEAS_REVIEW_DB=/reviews/interviews.sqlite
COPY --from=frontend /build/dist ./web/dist
COPY deploy/model.py deploy/run_web.py deploy/adapter.py deploy/check_model.py ./deploy/
COPY COMMANDS.md output/pdf/Inside-Sampheas-AI.pdf output/inside-sampheas/Inside-Sampheas.html /app/docs/
USER 10001:10001
EXPOSE 8765
CMD ["python", "-m", "deploy.run_web"]

FROM web-cpu AS web-gpu
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128 \
    && pip install --no-cache-dir transformers==5.24.0 accelerate bitsandbytes peft==0.21.3
COPY output/gemma_round2/gemma-feedback-adapter/adapter_config.json output/gemma_round2/gemma-feedback-adapter/adapter_model.safetensors /app/adapter/
RUN echo '3909d48edbcc125360496cdd60d4a8bb620dd0a21ea90d33f64902236e51f035  /app/adapter/adapter_model.safetensors' | sha256sum -c -
# Docker initializes the named volume from this directory on first use.
RUN install -d -o 10001 -g 10001 /models && touch /models/.sampheas && chown 10001:10001 /models/.sampheas
USER 10001:10001
ENV SAMPHEAS_ADAPTER_PATH=/app/adapter HF_HOME=/models HF_HUB_DOWNLOAD_TIMEOUT=120 SAMPHEAS_PRACTICE_GEMMA=1 SAMPHEAS_REQUIRE_GEMMA=1
