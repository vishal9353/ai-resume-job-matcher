import pytest
import requests

from matcher.config import ollama_url
from matcher.ollama_client import OllamaClient, OllamaError, obj, STR, parse_json


@pytest.mark.parametrize("raw", ['{"a": 1}', '```json\n{"a": 1}\n```', 'Sure! {"a": 1} Hope this helps.',
                                 '{"a": 1,}'])
def test_parse_recovers(raw):
    assert parse_json(raw) == {"a": 1}


@pytest.mark.parametrize("raw", ["", "no json", '{"a": ', "[1, 2]", None])
def test_parse_rejects(raw):
    with pytest.raises(OllamaError):
        parse_json(raw)


def test_retries_after_bad_reply(monkeypatch):
    replies = iter(["garbage", '{"x": "ok"}'])
    client = OllamaClient()
    monkeypatch.setattr(client, "_chat", lambda *a: next(replies))
    assert client.generate_json("s", "p", obj(x=STR)) == {"x": "ok"}


def test_gives_up_when_key_missing(monkeypatch):
    client = OllamaClient()
    monkeypatch.setattr(client, "_chat", lambda *a: "{}")
    with pytest.raises(OllamaError, match="missing"):
        client.generate_json("s", "p", obj(x=STR))


def test_connection_error_is_friendly(monkeypatch):
    client = OllamaClient()

    def boom(*a, **k):
        raise requests.ConnectionError()

    monkeypatch.setattr(client.session, "post", boom)
    with pytest.raises(OllamaError, match="Cannot connect"):
        client.generate_json("s", "p", obj(x=STR))


def test_host_normalisation():
    assert ollama_url("0.0.0.0") == "http://127.0.0.1:11434"
    assert ollama_url("0.0.0.0:11434") == "http://127.0.0.1:11434"
    assert ollama_url("") == "http://127.0.0.1:11434"
