#!/usr/bin/env python3

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rag.config import (
    OLLAMA_MODEL,
    TASK5_BUILD_INFO,
    TASK5_INDEX_DIR,
    TASK6_BUILD_INFO,
    TASK6_INDEX_DIR,
    UNKNOWN_ANSWER,
)
from rag.pipeline import RAGPipeline


def main() -> None:
    dry = "--dry-run" in sys.argv
    use_task5 = "--task5" in sys.argv
    use_task6 = "--task6" in sys.argv
    no_security = "--no-security" in sys.argv
    kwargs = {}
    if use_task6:
        kwargs = {
            "index_dir": TASK6_INDEX_DIR,
            "build_info_file": TASK6_BUILD_INFO,
        }
    elif use_task5:
        kwargs = {
            "index_dir": TASK5_INDEX_DIR,
            "build_info_file": TASK5_BUILD_INFO,
        }
    pipe = RAGPipeline(security_enabled=not no_security, **kwargs)
    print(
        f"Synth Wars RAG | Ollama: {OLLAMA_MODEL} | dry_run={dry} | "
        f"task5_index={use_task5} | task6_index={use_task6} | security={not no_security}"
    )
    print("Выход: exit / quit\n")

    while True:
        try:
            q = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nПока.")
            break
        if not q:
            continue
        if q.lower() in {"exit", "quit", "q"}:
            print("Пока.")
            break

        result = pipe.answer(q, use_llm=not dry)
        print(f"\nБот:\n{result.answer}\n")
        if result.chunks and result.answer != UNKNOWN_ANSWER:
            top = result.chunks[0]
            print(f"[top chunk score={top['score']} | {top['source']}]\n")


if __name__ == "__main__":
    main()
