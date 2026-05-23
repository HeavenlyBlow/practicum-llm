#!/usr/bin/env bash
set -euo pipefail

MODEL="${OLLAMA_MODEL:-qwen3:8b}"
SKIP_MODEL_PULL="${SKIP_MODEL_PULL:-0}"
SKIP_INDEX_BUILD="${SKIP_INDEX_BUILD:-0}"

docker compose build rag-bot
docker compose up -d ollama

echo "Waiting for Ollama service"
for _ in {1..30}; do
  if docker compose exec -T ollama ollama list >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

if [[ "${SKIP_MODEL_PULL}" != "1" ]]; then
  echo "Pulling Ollama model: ${MODEL}"
  docker compose exec -T ollama ollama pull "${MODEL}"
else
  echo "Skipping Ollama model pull"
fi

if [[ "${SKIP_INDEX_BUILD}" != "1" ]]; then
  echo "Building FAISS index inside the bot container"
  docker compose run --rm rag-bot python task3/scripts/build_index.py
else
  echo "Skipping FAISS index build"
fi

cat <<EOF

Docker setup is ready.

Run the bot:
  docker compose run --rm rag-bot

Run retrieval-only mode:
  docker compose run --rm rag-bot python task4/bot_repl.py --dry-run

Run task5 demo index:
  docker compose run --rm rag-bot python task5/scripts/build_index.py
  docker compose run --rm rag-bot python task4/bot_repl.py --task5

Fast build without model/index:
  SKIP_MODEL_PULL=1 SKIP_INDEX_BUILD=1 ./scripts/create_docker.sh
EOF
