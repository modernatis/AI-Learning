import importlib
import pytest
import config


def test_missing_ollama_url(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda: None)

    monkeypatch.delenv("OLLAMA_URL", raising=False)
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.2:3b")

    with pytest.raises(ValueError, match="OLLAMA_URL is missing"):
        importlib.reload(config)


def test_missing_ollama_model(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda: None)
    monkeypatch.setenv(
        "OLLAMA_URL",
        "http://localhost:11434/api/chat"
    )
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)

    with pytest.raises(ValueError, match="OLLAMA_MODEL is missing"):
        importlib.reload(config)