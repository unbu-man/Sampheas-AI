#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose -p sampheas_ai_khmer_qa_combined_clean -f "$PWD/compose.yaml" up -d --build --wait
echo "Sampheas-AI is ready at http://127.0.0.1:8765"
