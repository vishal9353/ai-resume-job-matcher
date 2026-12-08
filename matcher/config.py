"""Settings. Everything can be overridden with environment variables. No API keys are needed."""
import os


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def ollama_url(raw: str | None = None) -> str:
    """Normalise OLLAMA_HOST, which is often set to a bind address such as 0.0.0.0:11434."""
    url = (raw if raw is not None else os.getenv("OLLAMA_HOST", "")).strip().rstrip("/")
    if not url:
        return "http://127.0.0.1:11434"
    if "://" not in url:
        url = "http://" + url
        if url.count(":") == 1:
            url += ":11434"
    return url.replace("//0.0.0.0", "//127.0.0.1")


OLLAMA_URL = ollama_url()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
OLLAMA_TIMEOUT = _int_env("OLLAMA_TIMEOUT", 600)   # seconds; CPU-only machines are slow
OLLAMA_NUM_CTX = _int_env("OLLAMA_NUM_CTX", 8192)  # Ollama's small default would cut the resume off

MAX_FILE_MB = 5
MAX_PDF_PAGES = 10
MAX_DOCX_UNZIPPED_MB = 50
MAX_RESUME_CHARS = 12_000
MAX_JD_CHARS = 8_000
MIN_RESUME_CHARS = 100
MIN_JD_CHARS = 80
