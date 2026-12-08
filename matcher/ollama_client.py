"""Minimal client for the local Ollama HTTP API, with defensive JSON parsing."""
import json
import re

import requests

from . import config


class OllamaError(RuntimeError):
    """Ollama is unreachable or returned something unusable."""


def parse_json(raw: str) -> dict:
    """Pull a JSON object out of a model reply (handles code fences, chatter and trailing commas)."""
    if not isinstance(raw, str) or not raw.strip():
        raise OllamaError("The model returned an empty response.")
    text = re.sub(r"```(?:json)?", "", raw).strip()
    start = text.find("{")
    if start == -1:
        raise OllamaError("The model response did not contain JSON.")
    text = text[start:]
    for candidate in (text, re.sub(r",\s*([}\]])", r"\1", text)):
        try:
            value, _ = json.JSONDecoder().raw_decode(candidate)
        except (json.JSONDecodeError, RecursionError):
            continue
        if isinstance(value, dict):
            return value
    raise OllamaError("The model returned malformed or cut-off JSON.")


class OllamaClient:
    def __init__(self, url: str = config.OLLAMA_URL, model: str = config.OLLAMA_MODEL,
                 timeout: int = config.OLLAMA_TIMEOUT):
        self.url, self.model, self.timeout = url, model, timeout
        self.session = requests.Session()
        # Never send resume data through a system or corporate proxy to reach a local server.
        if re.match(r"https?://(127\.0\.0\.1|localhost|\[::1\])(:|/|$)", url):
            self.session.trust_env = False

    def status(self) -> tuple[bool, str]:
        try:
            response = self.session.get(f"{self.url}/api/tags", timeout=5)
            response.raise_for_status()
            names = [m.get("name", "") for m in response.json().get("models", [])]
        except (requests.RequestException, ValueError, AttributeError):
            return False, f"Ollama is not reachable at {self.url}. Start it with: ollama serve"
        wanted = self.model if ":" in self.model else f"{self.model}:latest"
        if wanted not in names:
            return False, f"Model not found. Run: ollama pull {self.model}"
        return True, f"Connected · {self.model}"

    def _chat(self, system: str, prompt: str, schema: dict, max_tokens: int,
              temperature: float = 0.1) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "stream": False,
            "format": schema,
            "options": {"temperature": temperature, "num_ctx": config.OLLAMA_NUM_CTX,
                        "num_predict": max_tokens},
        }
        try:
            response = self.session.post(f"{self.url}/api/chat", json=payload, timeout=self.timeout)
            if response.status_code == 400:  # older Ollama versions do not accept a JSON schema
                payload["format"] = "json"
                response = self.session.post(f"{self.url}/api/chat", json=payload, timeout=self.timeout)
            if response.status_code == 404:
                raise OllamaError(f"Model not found. Run: ollama pull {self.model}")
            response.raise_for_status()
            return response.json()["message"]["content"]
        except requests.Timeout as exc:
            raise OllamaError(f"The model took longer than {self.timeout}s. Raise OLLAMA_TIMEOUT.") from exc
        except requests.ConnectionError as exc:
            raise OllamaError(f"Cannot connect to Ollama at {self.url}. Is it running?") from exc
        except requests.RequestException as exc:
            raise OllamaError(f"Ollama request failed: {exc}") from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise OllamaError("Ollama returned an unexpected response.") from exc

    def generate_json(self, system: str, prompt: str, schema: dict, max_tokens: int = 2500,
                      retries: int = 1, temperature: float = 0.1) -> dict:
        """Ask for JSON; retry when the reply is malformed or lacks a required key."""
        error = OllamaError("No response from the model.")
        for attempt in range(retries + 1):
            note = "" if attempt == 0 else "\n\nReturn ONLY one complete, valid JSON object. Keep text short."
            raw = self._chat(system, prompt + note, schema, max_tokens + attempt * 1000, temperature)
            try:
                data = parse_json(raw)
                missing = [k for k in schema.get("required", []) if k not in data]
                if missing:
                    raise OllamaError(f"The model response is missing: {', '.join(missing)}.")
                return data
            except OllamaError as exc:
                error = exc
        raise error


# ---- helpers for coercing untrusted model output ----
def as_str(value, limit: int = 1500) -> str:
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def as_list(value) -> list:
    return value if isinstance(value, list) else []


def as_choice(value, allowed: tuple, default: str) -> str:
    cleaned = as_str(value).lower().replace(" ", "_").replace("-", "_")
    return cleaned if cleaned in allowed else default


# ---- schema helpers ----
STR = {"type": "string"}
STRS = {"type": "array", "items": STR}


def obj(**props) -> dict:
    return {"type": "object", "properties": props, "required": list(props)}


def arr(item: dict) -> dict:
    return {"type": "array", "items": item}
