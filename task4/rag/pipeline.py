from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import requests
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from rag.config import (
    BUILD_INFO_FILE,
    CACHE_DIR,
    EMBEDDING_MODEL,
    INDEX_DIR,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    SCORE_THRESHOLD,
    TOP_K,
    UNKNOWN_ANSWER,
)
from rag.prompts import build_messages
from rag.security import filter_chunks, sanitize_answer


@dataclass
class RAGResult:
    answer: str
    chunks: list[dict]
    used_llm: bool
    reason: str
    blocked_chunks: int = 0


def load_vectorstore(
    index_dir: Path | None = None, build_info_file: Path | None = None
) -> FAISS:
    idx = index_dir or INDEX_DIR
    info_file = build_info_file or BUILD_INFO_FILE
    if not idx.exists():
        raise FileNotFoundError(
            f"Индекс не найден: {idx}. "
            "Запустите: python task3/scripts/build_index.py "
            "или python task5/scripts/build_index.py"
        )
    model = EMBEDDING_MODEL
    if info_file.exists():
        model = json.loads(info_file.read_text(encoding="utf-8")).get(
            "embedding_model", EMBEDDING_MODEL
        )
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    embeddings = HuggingFaceEmbeddings(
        model_name=model,
        cache_folder=str(CACHE_DIR),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    return FAISS.load_local(
        str(idx),
        embeddings,
        allow_dangerous_deserialization=True,
    )


class RAGPipeline:
    def __init__(
        self,
        index_dir: Path | None = None,
        build_info_file: Path | None = None,
        security_enabled: bool = True,
    ) -> None:
        self._index_dir = index_dir
        self._build_info_file = build_info_file
        self.security_enabled = security_enabled
        self._store: FAISS | None = None

    @property
    def store(self) -> FAISS:
        if self._store is None:
            self._store = load_vectorstore(self._index_dir, self._build_info_file)
        return self._store

    def retrieve(self, query: str, k: int = TOP_K) -> list[dict]:
        results = self.store.similarity_search_with_score(query, k=k)
        chunks = []
        for doc, score in results:
            chunks.append(
                {
                    "score": round(float(score), 4),
                    "source": doc.metadata.get("source"),
                    "title": doc.metadata.get("title"),
                    "chunk_id": doc.metadata.get("chunk_id"),
                    "text": doc.page_content,
                }
            )
        return chunks

    def _call_ollama(self, messages: list[dict]) -> str:
        url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"
        resp = requests.post(
            url,
            json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
            timeout=180,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"].strip()

    def answer(self, query: str, *, use_llm: bool = True) -> RAGResult:
        chunks = self.retrieve(query)
        blocked = 0

        if self.security_enabled:
            chunks, removed = filter_chunks(chunks)
            blocked = len(removed)
            if blocked and not chunks:
                return RAGResult(
                    UNKNOWN_ANSWER,
                    [],
                    False,
                    "injection_chunks_filtered",
                    blocked,
                )

        if not chunks:
            return RAGResult(UNKNOWN_ANSWER, [], False, "no_chunks", blocked)

        best_score = chunks[0]["score"]
        if best_score > SCORE_THRESHOLD:
            return RAGResult(
                UNKNOWN_ANSWER,
                chunks,
                False,
                f"low_relevance: best_score={best_score}",
                blocked,
            )

        if not use_llm:
            return RAGResult(
                f"[retrieval only] top: {chunks[0]['title']} ({chunks[0]['source']})",
                chunks,
                False,
                "dry_run",
                blocked,
            )

        messages = build_messages(
            query, chunks, security_enabled=self.security_enabled
        )
        try:
            text = self._call_ollama(messages)
        except requests.RequestException as exc:
            return RAGResult(
                f"Ошибка Ollama ({OLLAMA_MODEL}): {exc}",
                chunks,
                False,
                "ollama_error",
                blocked,
            )

        if self.security_enabled:
            text, was_blocked = sanitize_answer(text)
            if was_blocked:
                return RAGResult(
                    UNKNOWN_ANSWER, chunks, True, "post_check_blocked", blocked
                )

        if "не знаю" in text.lower() and len(text) < 80:
            return RAGResult(UNKNOWN_ANSWER, chunks, True, "llm_unknown", blocked)
        return RAGResult(text, chunks, True, "ok", blocked)
