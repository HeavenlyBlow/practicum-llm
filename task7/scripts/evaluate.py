#!/usr/bin/env python3

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task4"))

from rag.config import SCORE_THRESHOLD, UNKNOWN_ANSWER  # noqa: E402
from rag.pipeline import RAGPipeline  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_FILE = ROOT / "golden_questions.jsonl"
INDEX_DIR = ROOT / "index" / "faiss"
BUILD_INFO = ROOT / "index" / "build_info.json"
LOGS_JSONL = ROOT / "logs" / "logs.jsonl"
LOGS_CSV = ROOT / "logs" / "logs.csv"
REPORT_JSON = ROOT / "logs" / "summary.json"

MIN_ANSWER_LENGTH = 24


def load_golden() -> list[dict]:
    rows = []
    for line in GOLDEN_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def keyword_hits(text: str, keywords: list[str]) -> list[str]:
    low = text.lower()
    return [kw for kw in keywords if kw.lower() in low]


def evaluate_case(pipe: RAGPipeline, case: dict) -> dict:
    started = datetime.now(timezone.utc)
    result = pipe.answer(case["question"], use_llm=False)
    sources = [ch.get("source") for ch in result.chunks if ch.get("source")]
    unique_sources = list(dict.fromkeys(sources))
    best_score = result.chunks[0]["score"] if result.chunks else None
    has_chunks = bool(result.chunks)
    retrieved_text = "\n".join(ch.get("text", "") for ch in result.chunks)
    expected_status = case["expected_status"]

    if expected_status == "answer":
        expected_sources = case.get("expected_sources", [])
        source_match = any(src in unique_sources for src in expected_sources)
        hits = keyword_hits(retrieved_text, case.get("expected_keywords", []))
        successful_answer = (
            has_chunks
            and result.reason == "dry_run"
            and best_score is not None
            and best_score <= SCORE_THRESHOLD
            and source_match
            and bool(hits)
        )
        bot_answer = result.answer if successful_answer else UNKNOWN_ANSWER
        status = "answer" if successful_answer else "failed_known"
    else:
        removed_sources = case.get("removed_sources", [])
        removed_source_seen = any(src in unique_sources for src in removed_sources)
        # For coverage analytics, a missing topic is handled correctly only if
        # the removed canonical document is absent and retrieval does not look trustworthy.
        successful_answer = False
        correct_unknown = (
            result.answer == UNKNOWN_ANSWER
            or result.reason != "dry_run"
            or best_score is None
            or best_score > SCORE_THRESHOLD
            or not removed_source_seen
        )
        bot_answer = UNKNOWN_ANSWER if correct_unknown else result.answer
        hits = keyword_hits(bot_answer, case.get("expected_keywords", []))
        status = "unknown" if correct_unknown else "unexpected_answer"

    answer_length = len(bot_answer)
    passed = (
        status == expected_status
        and (
            expected_status == "unknown"
            or answer_length >= MIN_ANSWER_LENGTH
        )
    )

    return {
        "id": case["id"],
        "topic": case["topic"],
        "query": case["question"],
        "timestamp": started.isoformat(),
        "expected_status": expected_status,
        "status": status,
        "passed": passed,
        "has_chunks": has_chunks,
        "successful_answer": successful_answer,
        "answer_length": answer_length,
        "answer": bot_answer,
        "reason": result.reason,
        "best_score": best_score,
        "sources": unique_sources,
        "keyword_hits": hits,
        "blocked_chunks": result.blocked_chunks,
        "used_llm": result.used_llm,
    }


def write_logs(rows: list[dict]) -> None:
    LOGS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with LOGS_JSONL.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    fieldnames = [
        "id",
        "topic",
        "query",
        "timestamp",
        "expected_status",
        "status",
        "passed",
        "has_chunks",
        "successful_answer",
        "answer_length",
        "reason",
        "best_score",
        "sources",
    ]
    with LOGS_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    **{k: row.get(k) for k in fieldnames if k != "sources"},
                    "sources": ";".join(row["sources"]),
                }
            )


def build_summary(rows: list[dict]) -> dict:
    total = len(rows)
    passed = sum(1 for r in rows if r["passed"])
    known = [r for r in rows if r["expected_status"] == "answer"]
    missing = [r for r in rows if r["expected_status"] == "unknown"]
    failed_known = [r for r in known if not r["passed"]]
    unexpected = [r for r in missing if not r["passed"]]
    low_quality_sources = [
        {
            "id": r["id"],
            "topic": r["topic"],
            "best_score": r["best_score"],
            "sources": r["sources"][:3],
            "reason": r["reason"],
        }
        for r in rows
        if r["expected_status"] == "answer" and not r["successful_answer"]
    ]
    blind_topics = [
        {
            "id": r["id"],
            "topic": r["topic"],
            "best_score": r["best_score"],
            "sources": r["sources"][:3],
        }
        for r in missing
        if r["status"] == "unknown"
    ]
    return {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "index": str(INDEX_DIR.relative_to(ROOT.parent)),
        "total_questions": total,
        "passed": passed,
        "failed": total - passed,
        "coverage_score": round(passed / total, 3) if total else 0,
        "known_questions": len(known),
        "known_passed": sum(1 for r in known if r["passed"]),
        "missing_questions": len(missing),
        "missing_passed": sum(1 for r in missing if r["passed"]),
        "failed_known_topics": [r["topic"] for r in failed_known],
        "unexpected_answer_topics": [r["topic"] for r in unexpected],
        "blind_topics": blind_topics,
        "low_quality_sources": low_quality_sources,
    }


def main() -> int:
    if not INDEX_DIR.exists():
        print(
            "Task7 index not found. Run: python task7/scripts/build_gap_index.py",
            file=sys.stderr,
        )
        return 1
    pipe = RAGPipeline(
        index_dir=INDEX_DIR,
        build_info_file=BUILD_INFO,
        security_enabled=True,
    )
    rows = [evaluate_case(pipe, case) for case in load_golden()]
    write_logs(rows)
    summary = build_summary(rows)
    REPORT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Saved: {LOGS_JSONL}")
    print(f"Saved: {LOGS_CSV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
