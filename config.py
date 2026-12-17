import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
TELEGRAM_BOT_TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:2b").strip()

try:
    OLLAMA_TIMEOUT_SECONDS = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300"))
    OLLAMA_NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "-1"))
    OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "8192"))
    OLLAMA_CONTEXT_MESSAGES = int(os.getenv("OLLAMA_CONTEXT_MESSAGES", "12"))
except ValueError as exc:
    raise RuntimeError("Konfigurasi Ollama harus berupa angka yang valid.") from exc

if OLLAMA_TIMEOUT_SECONDS <= 0:
    raise RuntimeError("OLLAMA_TIMEOUT_SECONDS harus lebih besar dari 0.")
if OLLAMA_NUM_PREDICT != -1 and OLLAMA_NUM_PREDICT < 64:
    raise RuntimeError("OLLAMA_NUM_PREDICT harus -1 (tanpa batas token) atau minimal 64.")
if OLLAMA_NUM_CTX < 4096:
    raise RuntimeError("OLLAMA_NUM_CTX minimal 4096.")
if OLLAMA_CONTEXT_MESSAGES < 2:
    raise RuntimeError("OLLAMA_CONTEXT_MESSAGES minimal 2.")

try:
    MAX_IMAGE_SIZE_MB = int(os.getenv("MAX_IMAGE_SIZE_MB", "10"))
except ValueError as exc:
    raise RuntimeError("MAX_IMAGE_SIZE_MB harus berupa bilangan bulat.") from exc

if MAX_IMAGE_SIZE_MB < 1:
    raise RuntimeError("MAX_IMAGE_SIZE_MB minimal 1 MB.")

MAX_IMAGE_SIZE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024
