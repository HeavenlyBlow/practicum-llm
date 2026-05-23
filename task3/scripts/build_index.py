#!/usr/bin/env python3

from __future__ import annotations

import json
import time
from pathlib import Path

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

ROOT = Path(__file__).resolve().parents[1]
KB_DIR = ROOT.parent / "task2" / "knowledge_base"
INDEX_DIR = ROOT / "index" / "faiss"
CHUNKS_FILE = ROOT / "index" / "chunks.jsonl"
BUILD_INFO_FILE = ROOT / "index" / "build_info.json"

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIM = 384
CACHE_DIR = ROOT / ".cache" / "hf"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def load_documents() -> list[Document]:
    docs: list[Document] = []
    for path in sorted(KB_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        if text.startswith("#"):
            first_line = text.split("\n", 1)[0].lstrip("# ").strip()
            if first_line:
                title = first_line
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "source": str(path.relative_to(ROOT.parent)),
                    "title": title,
                    "filename": path.name,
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
        chunk.metadata["chunk_id"] = f"{src}::chunk_{i}"
        chunk.metadata["chunk_index"] = i
    return chunks


def save_chunks_jsonl(chunks: list[Document]) -> None:
    CHUNKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with CHUNKS_FILE.open("w", encoding="utf-8") as f:
        for ch in chunks:
            row = {
                "chunk_id": ch.metadata.get("chunk_id"),
                "source": ch.metadata.get("source"),
                "title": ch.metadata.get("title"),
                "chunk_index": ch.metadata.get("chunk_index"),
                "text": ch.page_content[:500],
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    if not KB_DIR.exists():
        raise SystemExit(f"Knowledge base not found: {KB_DIR}")

    t0 = time.perf_counter()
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
    vectorstore = FAISS.from_documents(chunks, embeddings)
    embed_seconds = time.perf_counter() - t_embed

    INDEX_DIR.parent.mkdir(parents=True, exist_ok=True)
    vectorstore.save_local(str(INDEX_DIR))

    save_chunks_jsonl(chunks)

    total_seconds = time.perf_counter() - t0
    info = {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dim": EMBEDDING_DIM,
        "knowledge_base": str(KB_DIR.relative_to(ROOT.parent)),
        "documents": len(docs),
        "chunks": len(chunks),
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "vector_db": "FAISS",
        "index_path": str(INDEX_DIR.relative_to(ROOT)),
        "build_seconds": round(total_seconds, 2),
        "embed_index_seconds": round(embed_seconds, 2),
    }
    BUILD_INFO_FILE.write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
