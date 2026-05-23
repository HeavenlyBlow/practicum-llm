# Задание 2. Подготовка базы знаний

## Исходная и новая вселенная

| | |
|---|---|
| Источник | Вселенная **Star Wars**, вики [starwars.fandom.com](https://starwars.fandom.com) |
| Новый «корпоративный мир» | **Synth Wars** — те же сюжетные связи, но все узнаваемые имена и термины заменены |
| Словарь замен | `terms_map.json` |

Примеры подмены: Darth Vader → Xarn Velgor, Death Star → Void Core, The Force → Synth Flux, Jedi → Flux Knight.

## Структура

```
task2/
├── terms_map.json
├── data/source_pages.json    # список из 47 страниц
├── data/raw/                 # сырой текст после скачивания
├── knowledge_base/           # финальные .md (30+)
└── scripts/
    ├── fetch_wiki.py
    └── apply_terms.py
```

## Логика подмены

1. `fetch_wiki.py` — MediaWiki API (`action=parse`), очистка HTML через BeautifulSoup.
2. `apply_terms.py` — замена по `terms_map.json`, ключи отсортированы по длине (длинные фразы раньше коротких).
3. Регистронезависимая замена; после сборки — проверка на остатки оригинальных терминов.

## Запуск

Из корня репозитория:

```bash
source .venv/bin/activate
pip install requests beautifulsoup4
python task2/scripts/fetch_wiki.py
python task2/scripts/apply_terms.py
```

Итог: каталог `task2/knowledge_base/` — **47** документов `.md`, по одному файлу на сущность.
