"""Provider-aware LLM completion: EnMaaS by default, others via AI_PROVIDER."""

import os

import anthropic
from google import genai
from openai import OpenAI

ENMAAS_MODEL = "rits/zai-org/glm-5-3"
CLAUDE_MODEL = "claude-sonnet-4-6"
GROK_MODEL = "grok-3"
GROK_BASE_URL = "https://api.x.ai/v1"

VALID_PROVIDERS = ("enmaas", "gemini", "claude", "grok", "ollama", "vertex")


def complete(prompt: str) -> str:
    provider = os.environ.get("AI_PROVIDER", "").strip().lower()
    if provider:
        if provider not in VALID_PROVIDERS:
            raise RuntimeError(
                f"Unknown AI_PROVIDER '{provider}'. "
                f"Valid options: {', '.join(VALID_PROVIDERS)}"
            )
    elif os.environ.get("ENMAAS_KEY"):
        provider = "enmaas"
    elif os.environ.get("GEMINI_API_KEY"):
        provider = "gemini"
    else:
        raise RuntimeError(
            "No LLM provider configured: set ENMAAS_KEY (EnMaaS) or GEMINI_API_KEY "
            "(Gemini), or set AI_PROVIDER to select claude, grok or ollama"
        )
    return _PROVIDERS[provider](prompt)


def _complete_enmaas(prompt: str) -> str:
    api_key = os.environ.get("ENMAAS_KEY")
    if not api_key:
        raise RuntimeError("AI_PROVIDER=enmaas but ENMAAS_KEY is not set")
    base_url = os.environ.get("ENMAAS_BASE_URL")
    if not base_url:
        raise RuntimeError(
            "EnMaaS selected (ENMAAS_KEY is set) but ENMAAS_BASE_URL is not configured"
        )
    # shortcut: client built per call, fine at clipboard-rewrite volume; cache if this serves concurrent traffic
    # gateway intermittently drops TLS handshakes; extra connect retries keep requests under the client's 30s cap
    client = OpenAI(base_url=base_url, api_key=api_key, max_retries=3)
    response = client.chat.completions.create(
        model=ENMAAS_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return (response.choices[0].message.content or "").strip()


def _complete_gemini(prompt: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("AI_PROVIDER=gemini but GEMINI_API_KEY is not set")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=prompt,
    )
    return (response.text or "").strip()


def _complete_vertex(prompt: str) -> str:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project:
        raise RuntimeError(
            "AI_PROVIDER=vertex but GOOGLE_CLOUD_PROJECT is not set "
            "(auth uses gcloud ADC: gcloud auth application-default login)"
        )
    client = genai.Client(
        vertexai=True,
        project=project,
        location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"),
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return (response.text or "").strip()


def _complete_claude(prompt: str) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("AI_PROVIDER=claude but ANTHROPIC_API_KEY is not set")
    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


def _complete_grok(prompt: str) -> str:
    api_key = os.environ.get("XAI_API_KEY")
    if not api_key:
        raise RuntimeError("AI_PROVIDER=grok but XAI_API_KEY is not set")
    client = OpenAI(base_url=GROK_BASE_URL, api_key=api_key)
    response = client.chat.completions.create(
        model=GROK_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return (response.choices[0].message.content or "").strip()


def _complete_ollama(prompt: str) -> str:
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    client = OpenAI(base_url=f"{base_url}/v1", api_key="ollama")
    response = client.chat.completions.create(
        model=os.environ.get("OLLAMA_MODEL", "llama3"),
        messages=[{"role": "user", "content": prompt}],
    )
    return (response.choices[0].message.content or "").strip()


_PROVIDERS = {
    "enmaas": _complete_enmaas,
    "gemini": _complete_gemini,
    "vertex": _complete_vertex,
    "claude": _complete_claude,
    "grok": _complete_grok,
    "ollama": _complete_ollama,
}
