"""Tests for the provider-aware LLM completion helper."""

import types

import pytest

import src.llm as llm


def _fake_openai(monkeypatch, built, content):
    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.init_kwargs = kwargs
            built.append(self)
            self.chat = types.SimpleNamespace(
                completions=types.SimpleNamespace(create=self._create)
            )

        def _create(self, **kwargs):
            self.create_kwargs = kwargs
            return types.SimpleNamespace(
                choices=[
                    types.SimpleNamespace(
                        message=types.SimpleNamespace(content=content)
                    )
                ]
            )

    monkeypatch.setattr(llm, "OpenAI", FakeOpenAI)


def test_enmaas_used_when_no_gemini_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("ENMAAS_KEY", "k")
    monkeypatch.setenv("ENMAAS_BASE_URL", "https://gw.example/v1")
    built = []
    _fake_openai(monkeypatch, built, content=" out ")

    assert llm.complete("hi") == "out"

    client = built[0]
    assert client.init_kwargs == {
        "base_url": "https://gw.example/v1",
        "api_key": "k",
        "max_retries": 3,
    }
    assert client.create_kwargs["model"] == "rits/zai-org/glm-5-3"
    assert client.create_kwargs["messages"] == [{"role": "user", "content": "hi"}]


def test_enmaas_used_when_both_keys_set(monkeypatch):
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("ENMAAS_KEY", "k")
    monkeypatch.setenv("ENMAAS_BASE_URL", "https://gw.example/v1")
    built = []
    _fake_openai(monkeypatch, built, content=" out ")

    class NeverClient:
        def __init__(self, *args, **kwargs):
            raise AssertionError(
                "Gemini must not be used when both keys are set and EnMaaS is the default"
            )

    monkeypatch.setattr(llm.genai, "Client", NeverClient)

    assert llm.complete("hi") == "out"
    assert built[0].init_kwargs == {
        "base_url": "https://gw.example/v1",
        "api_key": "k",
        "max_retries": 3,
    }


def test_ai_provider_gemini_explicit(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("ENMAAS_KEY", "k")
    monkeypatch.setenv("ENMAAS_BASE_URL", "https://gw.example/v1")
    gen_calls = []

    class FakeModels:
        def generate_content(self, **kwargs):
            gen_calls.append(kwargs)
            return types.SimpleNamespace(text=" out ")

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(llm.genai, "Client", FakeClient)

    class NeverOpenAI:
        def __init__(self, *args, **kwargs):
            raise AssertionError(
                "OpenAI must not be constructed when AI_PROVIDER=gemini"
            )

    monkeypatch.setattr(llm, "OpenAI", NeverOpenAI)

    assert llm.complete("hi") == "out"
    assert gen_calls == [{"model": "models/gemini-2.5-flash", "contents": "hi"}]


def test_missing_all_keys_raises(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ENMAAS_KEY"):
        llm.complete("hi")


def test_enmaas_key_without_base_url_raises(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("ENMAAS_KEY", "k")
    monkeypatch.delenv("ENMAAS_BASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="ENMAAS_BASE_URL"):
        llm.complete("hi")


def test_none_content_returns_empty(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("ENMAAS_KEY", "k")
    monkeypatch.setenv("ENMAAS_BASE_URL", "https://gw.example/v1")
    built = []
    _fake_openai(monkeypatch, built, content=None)

    assert llm.complete("hi") == ""


def _fake_anthropic(monkeypatch, built, text):
    class FakeMessages:
        def create(self, **kwargs):
            self.create_kwargs = kwargs
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])

    class FakeAnthropic:
        def __init__(self, **kwargs):
            self.init_kwargs = kwargs
            built.append(self)
            self.messages = FakeMessages()

    monkeypatch.setattr(
        llm, "anthropic", types.SimpleNamespace(Anthropic=FakeAnthropic)
    )


def test_ai_provider_claude(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "claude")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    built = []
    _fake_anthropic(monkeypatch, built, text=" out ")

    assert llm.complete("hi") == "out"
    assert built[0].init_kwargs == {"api_key": "a"}
    assert built[0].messages.create_kwargs == {
        "model": "claude-sonnet-4-6",
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": "hi"}],
    }


def test_ai_provider_grok(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "grok")
    monkeypatch.setenv("XAI_API_KEY", "x")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    built = []
    _fake_openai(monkeypatch, built, content=" out ")

    assert llm.complete("hi") == "out"
    assert built[0].init_kwargs == {"base_url": "https://api.x.ai/v1", "api_key": "x"}
    assert built[0].create_kwargs["model"] == "grok-3"


def test_ai_provider_ollama(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "ollama")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    built = []
    _fake_openai(monkeypatch, built, content=" out ")

    assert llm.complete("hi") == "out"
    assert built[0].init_kwargs == {
        "base_url": "http://localhost:11434/v1",
        "api_key": "ollama",
    }
    assert built[0].create_kwargs["model"] == "llama3"


def test_ai_provider_unknown_raises(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "bogus")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    with pytest.raises(RuntimeError, match="Unknown AI_PROVIDER"):
        llm.complete("hi")


def test_ai_provider_missing_key_raises(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "claude")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        llm.complete("hi")


def test_ai_provider_vertex(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "vertex")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "proj")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_CLOUD_LOCATION", raising=False)
    built = []

    class FakeModels:
        def generate_content(self, **kwargs):
            self.gen_kwargs = kwargs
            return types.SimpleNamespace(text=" out ")

    class FakeClient:
        def __init__(self, **kwargs):
            self.init_kwargs = kwargs
            built.append(self)
            self.models = FakeModels()

    monkeypatch.setattr(llm.genai, "Client", FakeClient)

    assert llm.complete("hi") == "out"
    assert built[0].init_kwargs == {
        "vertexai": True,
        "project": "proj",
        "location": "us-central1",
    }
    assert built[0].models.gen_kwargs == {"model": "gemini-2.5-flash", "contents": "hi"}


def test_ai_provider_vertex_missing_project_raises(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "vertex")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENMAAS_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    with pytest.raises(RuntimeError, match="GOOGLE_CLOUD_PROJECT"):
        llm.complete("hi")
