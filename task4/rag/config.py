import os
from pathlib import Path

TASK4_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = TASK4_ROOT.parent
TASK3_ROOT = PROJECT_ROOT / "task3"
TASK5_ROOT = PROJECT_ROOT / "task5"

DEFAULT_INDEX_DIR = TASK3_ROOT / "index" / "faiss"
DEFAULT_BUILD_INFO = TASK3_ROOT / "index" / "build_info.json"
TASK5_INDEX_DIR = TASK5_ROOT / "index" / "faiss"
TASK5_BUILD_INFO = TASK5_ROOT / "index" / "build_info.json"
TASK6_ROOT = PROJECT_ROOT / "task6"
TASK6_INDEX_DIR = TASK6_ROOT / "index" / "faiss"
TASK6_BUILD_INFO = TASK6_ROOT / "index" / "build_info.json"

INDEX_DIR = Path(os.environ.get("RAG_INDEX_DIR", DEFAULT_INDEX_DIR))
BUILD_INFO_FILE = Path(os.environ.get("RAG_BUILD_INFO", DEFAULT_BUILD_INFO))
CACHE_DIR = TASK3_ROOT / ".cache" / "hf"

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
TOP_K = 4
SCORE_THRESHOLD = 1.01

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")

UNKNOWN_ANSWER = "Я не знаю."
