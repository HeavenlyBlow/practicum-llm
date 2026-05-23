#!/usr/bin/env python3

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
SOURCE_KB = PROJECT / "task2" / "knowledge_base"
GAP_KB = ROOT / "knowledge_base_gap"
INDEX_DIR = ROOT / "index" / "faiss"
BUILD_INFO = ROOT / "index" / "build_info.json"
CACHE_DIR = PROJECT / "task3" / ".cache" / "hf"

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIM = 384
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

REMOVED_FILES = {
    "darth_vader.md": "Xarn Velgor",
    "the_force.md": "Synth Flux",
    "death_star.md": "Void Core",
}


def prepare_gap_kb() -> list[dict]:
    if not SOURCE_KB.exists():
        raise FileNotFoundError(f"Source knowledge base not found: {SOURCE_KB}")
    if GAP_KB.exists():
        shutil.rmtree(GAP_KB)
    GAP_KB.mkdir(parents=True)

    removed: list[dict] = []
    for src in sorted(SOURCE_KB.glob("*.md")):
        if src.name in REMOVED_FILES:
            removed.append(
                {
                    "file": str(src.relative_to(PROJECT)),
                    "topic": REMOVED_FILES[src.name],
                }
            )
            continue
        shutil.copy2(src, GAP_KB / src.name)
    return removed


def load_documents() -> list[Document]:
    docs: list[Document] = []
    for path in sorted(GAP_KB.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        if text.startswith("#"):
            first_line = text.split("\n", 1)[0].lstrip("# ").strip()
            if first_line:
                title = first_line
        original_source = f"task2/knowledge_base/{path.name}"
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "source": original_source,
                    "title": title,
                    "filename": path.name,
                    "gap_index": True,
                },
            )
        )
    return docs


def split_documents(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    for i, chunk in enumerate(chunks):
        src = chunk.metadata.get("source", "unknown")
        chunk.metadata["chunk_id"] = f"{src}::gap_chunk_{i}"
        chunk.metadata["chunk_index"] = i
    return chunks


def main() -> None:
    t0 = time.perf_counter()
    removed = prepare_gap_kb()
    docs = load_documents()
    chunks = split_documents(docs)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        cache_folder=str(CACHE_DIR),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    t_embed = time.perf_counter()
    store = FAISS.from_documents(chunks, embeddings)
    embed_seconds = time.perf_counter() - t_embed

    INDEX_DIR.parent.mkdir(parents=True, exist_ok=True)
    if INDEX_DIR.exists():
        shutil.rmtree(INDEX_DIR)
    store.save_local(str(INDEX_DIR))

    info = {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dim": EMBEDDING_DIM,
        "source_knowledge_base": str(SOURCE_KB.relative_to(PROJECT)),
        "gap_knowledge_base": str(GAP_KB.relative_to(PROJECT)),
        "documents": len(docs),
        "chunks": len(chunks),
        "removed_documents": removed,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "vector_db": "FAISS",
        "index_path": str(INDEX_DIR.relative_to(PROJECT)),
        "build_seconds": round(time.perf_counter() - t0, 2),
        "embed_index_seconds": round(embed_seconds, 2),
    }
    BUILD_INFO.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
