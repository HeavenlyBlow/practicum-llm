FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-docker.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements-docker.txt

COPY . .

ENV RAG_INDEX_DIR=/app/task3/index/faiss \
    RAG_BUILD_INFO=/app/task3/index/build_info.json \
    OLLAMA_BASE_URL=http://ollama:11434 \
    OLLAMA_MODEL=qwen3:8b

CMD ["python", "task4/bot_repl.py"]
