"""LLM providers. Credentials travel in headers / the official SDK client,
never in the URL."""
from __future__ import annotations

import json
from typing import Optional, Protocol

import requests


class ProviderError(RuntimeError):
    """Transport / API failure (retryable)."""


class LLMProvider(Protocol):
    name: str
    model: str

    def complete_json(self, prompt: str, *, temperature: float, seed: Optional[int], timeout: float) -> str: ...


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, client=None):
        self.model = model
        if client is not None:
            self._client = client
        else:
            from google import genai  # official SDK
            self._client = genai.Client(api_key=api_key)

    def complete_json(self, prompt, *, temperature, seed, timeout):
        try:
            from google.genai import types
            config = types.GenerateContentConfig(
                temperature=temperature, seed=seed, response_mime_type="application/json",
                http_options=types.HttpOptions(timeout=int(timeout * 1000)))
        except ImportError:                       # injected fake client in tests
            config = {"temperature": temperature, "seed": seed, "response_mime_type": "application/json"}
        try:
            resp = self._client.models.generate_content(model=self.model, contents=prompt, config=config)
        except Exception as err:                  # SDK raises its own hierarchy
            raise ProviderError(f"Gemini request failed: {err}") from err
        text = getattr(resp, "text", None)
        if not text:
            raise ProviderError("Gemini returned an empty response")
        return text


class OpenAICompatProvider:
    """Any OpenAI-compatible chat-completions endpoint (Ollama, vLLM, llama.cpp
    server, OpenAI...). This is the route for an open-weights model."""
    name = "openai_compat"

    def __init__(self, base_url: str, model: str, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key

    def complete_json(self, prompt, *, temperature, seed, timeout):
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                   "temperature": temperature, "response_format": {"type": "json_object"}}
        if seed is not None:
            payload["seed"] = seed
        try:
            r = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=timeout)
        except requests.RequestException as err:
            raise ProviderError(f"request failed: {err}") from err
        if r.status_code != 200:
            raise ProviderError(f"HTTP {r.status_code}: {r.text[:200]}")
        try:
            return r.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError) as err:
            raise ProviderError(f"unexpected response shape: {err}") from err
