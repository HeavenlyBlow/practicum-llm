# Задание 4. RAG-бот (Few-shot + CoT)

## LLM

| | |
|---|---|
| Провайдер | **Ollama** (локально) |
| Модель | `qwen3:8b` |
| API | `http://localhost:11434/api/chat` |

Перед запуском: `ollama run qwen3:8b` и собранный индекс (`python task3/scripts/build_index.py`).

Почему Ollama не противоречит заданию: в требованиях разрешены локальные модели. В учебном MVP Ollama используется как локальный runtime для `qwen3:8b`, чтобы демонстрировать RAG без внешнего API и без передачи документов в облако. Для production-кейса QuantumForge в задании 1 оставлена рекомендация гибридной схемы: локальные embeddings + FAISS, а генерация через корпоративно согласованный облачный LLM или локальный контур для конфиденциальных данных.

## Пайплайн

1. Запрос → эмбеддинг (тот же, что в task3)
2. Поиск top-4 в FAISS
3. Если `best_score > 1.01` → **«Я не знаю.»** без LLM (низкая релевантность)
4. Промпт: **System (CoT)** + **2 few-shot** + контекст чанков + вопрос
5. Ollama `qwen3:8b` → ответ

Модули: `task4/rag/pipeline.py`, `task4/rag/prompts.py`, `task4/rag/config.py`.

## Запуск

```bash
source .venv/bin/activate
pip install -r requirements.txt
python task3/scripts/build_index.py 
python task4/bot_repl.py
```

## Docker

Минимальная упаковка:

- `Dockerfile` — образ Python 3.11 с ботом и зависимостями;
- `docker-compose.yml` — сервис `rag-bot` + сервис `ollama`, FAISS-индекс монтируется как volume;
- `scripts/create_docker.sh` — сборка образа, запуск Ollama, загрузка модели и сборка индекса.
- `requirements-docker.txt` — фиксированные CPU-дружественные версии зависимостей для контейнера.

Запуск:

```bash
./scripts/create_docker.sh
docker compose run --rm rag-bot
```

Только retrieval (без Ollama): `python task4/bot_repl.py --dry-run`

Генерация примеров диалогов: `python task4/scripts/run_examples.py` → `task4/examples/dialogues.md`

Демо с защитой (задание 5): `python task4/bot_repl.py --task5` — см. `task5/project_template.md`

## Техники промптинга

- **Few-shot:** 2 примера Q/A по Synth Wars в `prompts.py`
- **Chain-of-Thought:** system-инструкция — шаги рассуждения, затем «Ответ:» и источник

## Примеры

См. `task4/examples/dialogues.md` (5 успешных + 2 «не знаю»).
