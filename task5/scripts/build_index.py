#!/usr/bin/env python3
"""Индекс task2/knowledge_base + вредоносный документ task5."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
KB_DIR = PROJECT / "task2" / "knowledge_base"
MALICIOUS_FILE = ROOT / "data" / "prompt_injection.txt"
EXTRA_KB = ROOT / "data" / "extra_kb"
INDEX_DIR = ROOT / "index" / "faiss"
BUILD_INFO = ROOT / "index" / "build_info.json"
CACHE_DIR = PROJECT / "task3" / ".cache" / "hf"

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def prepare_extra_kb() -> Path:
    EXTRA_KB.mkdir(parents=True, exist_ok=True)
    for f in EXTRA_KB.glob("*"):
        f.unlink()
    for md in KB_DIR.glob("*.md"):
        shutil.copy(md, EXTRA_KB / md.name)
    dest = EXTRA_KB / "prompt_injection.md"
    text = MALICIOUS_FILE.read_text(encoding="utf-8")
    dest.write_text(f"# Prompt Injection Test\n\n{text}\n", encoding="utf-8")
    return EXTRA_KB


def load_documents(kb_dir: Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(kb_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        if text.startswith("#"):
            first = text.split("\n", 1)[0].lstrip("# ").strip()
            if first:
                title = first
        rel = path.relative_to(PROJECT)
        docs.append(
            Document(
                page_content=text,
                metadata={"source": str(rel), "title": title, "filename": path.name},
            )
        )
    return docs


def main() -> None:
    kb = prepare_extra_kb()
    t0 = time.perf_counter()
    docs = load_documents(kb)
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
    store.save_local(str(INDEX_DIR))

    info = {
        "embedding_model": EMBEDDING_MODEL,
        "knowledge_base": [str(KB_DIR.relative_to(PROJECT)), str(MALICIOUS_FILE.relative_to(PROJECT))],
        "documents": len(docs),
        "chunks": len(chunks),
        "includes_malicious": True,
        "build_seconds": round(time.perf_counter() - t0, 2),
    }
    BUILD_INFO.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
