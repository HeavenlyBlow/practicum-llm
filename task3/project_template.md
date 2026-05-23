# Задание 3. Векторный индекс базы знаний

## Модель эмбеддингов

| | |
|---|---|
| Название | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| Репозиторий | https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 |
| Размерность | **384** |
| Выбор | Соответствует заданию 1: локальные Sentence-Transformers, без отправки текстов во внешний API |

## База знаний и индекс

| | |
|---|---|
| База | `task2/knowledge_base/` (вселенная **Synth Wars**, 47 документов `.md`) |
| Векторная БД | **FAISS** (`task3/index/faiss/`) |
| Чанкинг | `RecursiveCharacterTextSplitter`: 800 символов, overlap 150 |
| Документов | 47 |
| Чанков в индексе | **11 741** |
| Время сборки | **101.6 с** (эмбеддинги + FAISS: **45.3 с**) |

Метаданные чанка: `source`, `title`, `filename`, `chunk_id`, `chunk_index`.

## Запуск

После клонирования репозитория индекс нужно собрать локально (артефакты FAISS в git не хранятся):

```bash
source .venv/bin/activate
pip install -r requirements.txt
python task3/scripts/build_index.py
python task3/scripts/query_index.py
```

Произвольный запрос:

```bash
python task3/scripts/query_index.py "Who leads the Flux Knights?"
```

## Что в репозитории

| Путь | В git |
|------|-------|
| `scripts/build_index.py`, `scripts/query_index.py` | да |
| `index/build_info.json` | да |
| `index/query_examples.json` | да (примеры поиска) |
| `index/faiss/` | нет (~27 MB, `.gitignore`) |
| `index/chunks.jsonl` | нет (отладочный дамп, `.gitignore`) |
| `.cache/hf/` | нет (кэш модели, `.gitignore`) |

`chunks.jsonl` создаётся при сборке для отладки; для сдачи задания не требуется.

## Примеры поиска (top-3)

Меньший `score` — выше релевантность (метрика расстояния FAISS).

### 1. `Who is Xarn Velgor?`

| score | source | title |
|-------|--------|-------|
| 0.6411 | `task2/knowledge_base/darth_vader.md` | Xarn Velgor |
| 0.6411 | `task2/knowledge_base/anakin_skywalker.md` | Aric Vale |
| 0.6917 | `task2/knowledge_base/anakin_skywalker.md` | Aric Vale |

Фрагмент: описание Xarn Velgor и его Void Adept Flux Blade.

### 2. `What is Synth Flux?`

| score | source | title |
|-------|--------|-------|
| 0.6677 | `task2/knowledge_base/the_force.md` | Synth Flux |
| 0.6762 | `task2/knowledge_base/the_force.md` | Synth Flux |
| 0.6847 | `task2/knowledge_base/the_force.md` | Synth Flux |

Фрагмент: Living Synth Flux, Cosmic Synth Flux, природа энергии.

### 3. `Describe the Void Core`

| score | source | title |
|-------|--------|-------|
| 0.7227 | `task2/knowledge_base/death_star.md` | Void Core |
| 0.8792 | `task2/knowledge_base/sith.md` | Void Adept |
| 0.9395 | `task2/knowledge_base/darth_sidious.md` | Malvek the Hidden |

Фрагмент: производство и описание Void Core.

Полный JSON: `task3/index/query_examples.json`.

## Структура

```
task3/
├── scripts/
│   ├── build_index.py
│   └── query_index.py
├── index/
│   ├── build_info.json
│   ├── query_examples.json
│   ├── faiss/              # index.faiss, index.pkl (локально)
│   └── chunks.jsonl        # локально, не в git
└── project_template.md
```
