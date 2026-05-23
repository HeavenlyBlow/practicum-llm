#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
KB_BASE = PROJECT / "task2" / "knowledge_base"
INBOX = ROOT / "inbox"
CORPUS = ROOT / "corpus"
STATE_DIR = ROOT / "state"
MANIFEST_FILE = STATE_DIR / "manifest.json"
INDEX_DIR = ROOT / "index" / "faiss"
BUILD_INFO = ROOT / "index" / "build_info.json"
LOGS_DIR = ROOT / "logs"
CACHE_DIR = PROJECT / "task3" / ".cache" / "hf"

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
MAX_RETRIES = 1

SOURCE_DIRS = [
    ("task2/knowledge_base", KB_BASE, ["*.md"]),
    ("task6/inbox", INBOX, ["*.md", "*.txt"]),
]


def iter_source_files() -> list[tuple[str, Path]]:
    files: list[tuple[str, Path]] = []
    for label, base, patterns in SOURCE_DIRS:
        if not base.exists():
            continue
        seen: set[Path] = set()
        for pattern in patterns:
            for path in sorted(base.glob(pattern)):
                if path.is_file() and path not in seen:
                    seen.add(path)
                    files.append((label, path))
    return files


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def scan_sources() -> dict[str, dict]:
    manifest: dict[str, dict] = {}
    for label, path in iter_source_files():
        rel = str(path.relative_to(PROJECT))
        manifest[rel] = {
            "source_label": label,
            "path": rel,
            "sha256": file_hash(path),
            "size_bytes": path.stat().st_size,
            "mtime": path.stat().st_mtime,
        }
    return manifest


def diff_manifest(old: dict, new: dict) -> tuple[list[str], list[str], list[str]]:
    old_keys, new_keys = set(old), set(new)
    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)
    changed = sorted(
        k for k in old_keys & new_keys if old[k].get("sha256") != new[k].get("sha256")
    )
    return added, changed, removed


def sync_corpus() -> None:
    """Копия всех источников в task6/corpus для единого снимка."""
    if CORPUS.exists():
        shutil.rmtree(CORPUS)
    CORPUS.mkdir(parents=True)
    for _, path in iter_source_files():
        dest = CORPUS / path.name
        if dest.exists():
            dest = CORPUS / f"{path.parent.name}_{path.name}"
        shutil.copy2(path, dest)


def load_documents() -> list[Document]:
    docs: list[Document] = []
    for _, path in iter_source_files():
        text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        if text.startswith("#"):
            first = text.split("\n", 1)[0].lstrip("# ").strip()
            if first:
                title = first
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "source": str(path.relative_to(PROJECT)),
                    "title": title,
                    "filename": path.name,
                },
            )
        )
    return docs


def index_size_bytes() -> int:
    total = 0
    if INDEX_DIR.exists():
        for f in INDEX_DIR.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
    return total


def write_log_line(log_path: Path, line: str) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_update() -> dict:
    started = datetime.now(timezone.utc)
    log_name = f"update_{started.strftime('%Y%m%d_%H%M%S')}.log"
    log_path = LOGS_DIR / log_name

    old_manifest: dict = {}
    if MANIFEST_FILE.exists():
        old_manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))

    new_manifest = scan_sources()
    added, changed, removed = diff_manifest(old_manifest, new_manifest)

    write_log_line(log_path, f"[{started.isoformat()}] START update_index.py")
    write_log_line(
        log_path,
        f"scan: total_files={len(new_manifest)} added={len(added)} "
        f"changed={len(changed)} removed={len(removed)}",
    )

    sync_corpus()
    docs = load_documents()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(docs)
    for i, ch in enumerate(chunks):
        src = ch.metadata.get("source", "unknown")
        ch.metadata["chunk_id"] = f"{src}::chunk_{i}"

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        cache_folder=str(CACHE_DIR),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    store = FAISS.from_documents(chunks, embeddings)
    INDEX_DIR.parent.mkdir(parents=True, exist_ok=True)
    if INDEX_DIR.exists():
        shutil.rmtree(INDEX_DIR)
    store.save_local(str(INDEX_DIR))

    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.write_text(
        json.dumps(new_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    finished = datetime.now(timezone.utc)
    idx_size = index_size_bytes()
    summary = {
        "status": "ok",
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "duration_seconds": round((finished - started).total_seconds(), 2),
        "files_total": len(new_manifest),
        "files_added": len(added),
        "files_changed": len(changed),
        "files_removed": len(removed),
        "added_paths": added,
        "changed_paths": changed,
        "documents": len(docs),
        "chunks_total": len(chunks),
        "new_chunks_estimate": len(added) + len(changed),
        "index_size_bytes": idx_size,
        "index_path": str(INDEX_DIR.relative_to(PROJECT)),
        "errors": [],
        "log_file": str(log_path.relative_to(PROJECT)),
    }
    BUILD_INFO.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (LOGS_DIR / "last_update.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    human = (
        f"index updated at {finished.strftime('%Y-%m-%d %H:%M UTC')}, "
        f"{len(added)} files added, {len(changed)} changed, "
        f"{len(chunks)} chunks, 0 errors"
    )
    write_log_line(log_path, human)
    write_log_line(log_path, json.dumps(summary, ensure_ascii=False))
    write_log_line(log_path, f"[{finished.isoformat()}] END ok")
    summary["message"] = human
    return summary


def main() -> int:
    attempt = 0
    while attempt <= MAX_RETRIES:
        try:
            result = run_update()
            print(result["message"])
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        except Exception as exc:  # noqa: BLE001
            attempt += 1
            err_log = LOGS_DIR / "errors.log"
            write_log_line(err_log, f"{datetime.now(timezone.utc).isoformat()} {exc}")
            write_log_line(err_log, traceback.format_exc())
            if attempt > MAX_RETRIES:
                print(f"FAILED after {MAX_RETRIES + 1} attempts: {exc}", file=sys.stderr)
                return 1
            time.sleep(5)
    return 1


if __name__ == "__main__":
    sys.exit(main())
