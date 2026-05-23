#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "index" / "faiss"
BUILD_INFO_FILE = ROOT / "index" / "build_info.json"

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
CACHE_DIR = ROOT / ".cache" / "hf"

DEFAULT_QUERIES = [
    "Who is Xarn Velgor?",
    "What is Synth Flux?",
    "Describe the Void Core",
]


def load_vectorstore() -> FAISS:
    info = json.loads(BUILD_INFO_FILE.read_text(encoding="utf-8"))
    model = info.get("embedding_model", EMBEDDING_MODEL)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    embeddings = HuggingFaceEmbeddings(
        model_name=model,
        cache_folder=str(CACHE_DIR),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    return FAISS.load_local(
        str(INDEX_DIR),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def search(query: str, k: int = 3) -> list[dict]:
    store = load_vectorstore()
    results = store.similarity_search_with_score(query, k=k)
    out = []
    for doc, score in results:
        out.append(
            {
                "query": query,
                "score": round(float(score), 4),
                "chunk_id": doc.metadata.get("chunk_id"),
                "source": doc.metadata.get("source"),
                "title": doc.metadata.get("title"),
                "snippet": doc.page_content[:280].replace("\n", " "),
            }
        )
    return out


def main() -> None:
    queries = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_QUERIES
    all_results = []
    for q in queries:
        hits = search(q)
        all_results.append({"query": q, "hits": hits})
        print(f"\n=== Query: {q} ===")
        for i, hit in enumerate(hits, 1):
            print(f"\n--- Hit {i} (score={hit['score']}) ---")
            print(f"source: {hit['source']}")
            print(f"chunk_id: {hit['chunk_id']}")
            print(f"title: {hit['title']}")
            print(f"snippet: {hit['snippet']}...")

    out_file = ROOT / "index" / "query_examples.json"
    out_file.write_text(
        json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nSaved: {out_file}")


if __name__ == "__main__":
    main()
