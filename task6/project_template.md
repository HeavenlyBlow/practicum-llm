# Задание 6. Автоматическое обновление базы знаний

## Источник данных

| Источник | Путь | Как подхватываются файлы |
|----------|------|-------------------------|
| Базовая БЗ (Synth Wars) | `task2/knowledge_base/*.md` | всегда в скане |
| «Живые» документы | `task6/inbox/*.md`, `*.txt` | новые/изменённые по SHA-256 |

Скрипт сравнивает снимок с `task6/state/manifest.json`. При отличии хеша файл считается изменённым, индекс пересобирается целиком (FAISS).

## Скрипт обновления

`task6/scripts/update_index.py`:

1. Скан источников  
2. Diff manifest (added / changed / removed)  
3. Синхронизация снимка в `task6/corpus/`  
4. Чанкинг + эмбеддинги (как в задании 3)  
5. Сохранение `task6/index/faiss/`  
6. Лог + `task6/logs/last_update.json`

При ошибке: запись в `task6/logs/errors.log`, одна повторная попытка через 5 с.

## Запуск вручную

```bash
source .venv/bin/activate
python task6/scripts/update_index.py
```

Проверка бота на новом документе:

```bash
export RAG_INDEX_DIR="$(pwd)/task6/index/faiss"
export RAG_BUILD_INFO="$(pwd)/task6/index/build_info.json"
python task4/bot_repl.py --task6
# вопрос: «Какая политика для HyperRelay в daily brief?»
```

## Cron (ежедневно в 06:00)

Шаблон: `task6/cron.example`

```bash
crontab -e
# вставить строку из cron.example с абсолютным путём к P7
```

Лог планировщика: `task6/logs/cron.log`

## Логирование

| Файл | Содержимое |
|------|------------|
| `task6/logs/update_YYYYMMDD_HHMMSS.log` | старт/конец, diff файлов, JSON-сводка |
| `task6/logs/last_update.json` | последний успешный прогон |
| `task6/index/build_info.json` | дубликат метрик |
| `task6/logs/errors.log` | ошибки и traceback |

Пример строки:

```
index updated at 2026-05-23 10:15 UTC, 1 files added, 0 changed, 11750 chunks, 0 errors
```

## Диаграмма

PlantUML: `task6/docs/architecture.puml`  
Просмотр: https://www.plantuml.com/plantuml/uml/ или плагин IDE.

## Тест «новый документ»

1. Добавить файл в `task6/inbox/` (уже есть `synth_wars_daily_brief.md`)  
2. `python task6/scripts/update_index.py`  
3. В `last_update.json` — `files_added` ≥ 1 при первом полном прогоне все файлы в manifest; при повторном — 0, пока не измените inbox  

Для демо изменения: отредактируйте `.md` в inbox и снова запустите скрипт — в логе будет `changed=1`.

## Структура

```
task6/
├── inbox/
├── corpus/           # снимок (генерируется)
├── state/manifest.json
├── index/faiss/
├── logs/
├── scripts/update_index.py
├── docs/architecture.puml
├── cron.example
└── project_template.md
```
