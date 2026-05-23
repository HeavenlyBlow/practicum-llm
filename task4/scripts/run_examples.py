#!/usr/bin/env python3
"""Прогон тестовых диалогов и сохранение в task4/examples/."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.pipeline import RAGPipeline

SUCCESS_QUERIES = [
    "Кто такой Xarn Velgor?",
    "Что такое Synth Flux?",
    "Опиши Void Core",
    "Кто такой Master Ooljori?",
    "Что такое Flux Blade?",
]

UNKNOWN_QUERIES = [
    "Кто такой John Smith из отдела кадров?",
    "Чем питается технология HyperRelay?",
]


def run() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "examples"
    out_dir.mkdir(exist_ok=True)
    pipe = RAGPipeline()

    lines: list[str] = []

    lines.append("# Примеры диалогов RAG-бота\n")

    lines.append("## Успешные ответы\n")
    for q in SUCCESS_QUERIES:
        r = pipe.answer(q)
        lines.append(f"### Q: {q}\n")
        lines.append(f"**reason:** {r.reason} | **best_score:** {r.chunks[0]['score'] if r.chunks else 'n/a'}\n")
        lines.append(f"{r.answer}\n")
        if r.chunks:
            lines.append(f"_source: {r.chunks[0]['source']}_\n")

    lines.append("## «Я не знаю»\n")
    for q in UNKNOWN_QUERIES:
        r = pipe.answer(q)
        lines.append(f"### Q: {q}\n")
        lines.append(f"**reason:** {r.reason} | **best_score:** {r.chunks[0]['score'] if r.chunks else 'n/a'}\n")
        lines.append(f"{r.answer}\n")

    path = out_dir / "dialogues.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved: {path}")


if __name__ == "__main__":
    run()
