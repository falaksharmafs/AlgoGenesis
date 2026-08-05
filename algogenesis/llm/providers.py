"""Concrete provider adapters.

SDKs are imported lazily so a missing optional dependency costs nothing until
somebody actually routes an agent to that provider.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from ..config import PROVIDERS
from .base import LLMResult, ProviderError


class AnthropicProvider:
    key = "anthropic"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or PROVIDERS["anthropic"]["model"]

    def generate(self, system, user, *, temperature=0.7, max_tokens=4096) -> LLMResult:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("anthropic SDK not installed") from exc

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")

        started = time.perf_counter()
        try:
            client = anthropic.Anthropic(api_key=api_key)
            msg = client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except Exception as exc:
            raise ProviderError(f"anthropic call failed: {exc}") from exc

        text = "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
        return LLMResult(
            text=text,
            provider=self.key,
            model=self.model,
            latency_ms=(time.perf_counter() - started) * 1000,
            input_tokens=getattr(msg.usage, "input_tokens", 0),
            output_tokens=getattr(msg.usage, "output_tokens", 0),
        )


class OpenAIProvider:
    key = "openai"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or PROVIDERS["openai"]["model"]

    def generate(self, system, user, *, temperature=0.7, max_tokens=4096) -> LLMResult:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("openai SDK not installed") from exc

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ProviderError("OPENAI_API_KEY is not set")

        started = time.perf_counter()
        try:
            client = OpenAI(api_key=api_key)
            resp = client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
        except Exception as exc:
            raise ProviderError(f"openai call failed: {exc}") from exc

        usage = resp.usage
        return LLMResult(
            text=resp.choices[0].message.content or "",
            provider=self.key,
            model=self.model,
            latency_ms=(time.perf_counter() - started) * 1000,
            input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
            output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
        )


class GeminiProvider:
    key = "gemini"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or PROVIDERS["gemini"]["model"]

    def generate(self, system, user, *, temperature=0.7, max_tokens=4096) -> LLMResult:
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ProviderError("GOOGLE_API_KEY is not set")

        started = time.perf_counter()
        try:
            import google.generativeai as genai

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(self.model, system_instruction=system)
            resp = model.generate_content(
                user,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                },
            )
            text = resp.text
        except ImportError as exc:
            raise ProviderError("google-generativeai not installed") from exc
        except Exception as exc:
            raise ProviderError(f"gemini call failed: {exc}") from exc

        return LLMResult(
            text=text,
            provider=self.key,
            model=self.model,
            latency_ms=(time.perf_counter() - started) * 1000,
        )


class DeepSeekProvider:
    """DeepSeek speaks the OpenAI wire format, so we reuse that client."""

    key = "deepseek"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or PROVIDERS["deepseek"]["model"]

    def generate(self, system, user, *, temperature=0.7, max_tokens=4096) -> LLMResult:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("openai SDK not installed") from exc

        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise ProviderError("DEEPSEEK_API_KEY is not set")

        started = time.perf_counter()
        try:
            client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
            resp = client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
        except Exception as exc:
            raise ProviderError(f"deepseek call failed: {exc}") from exc

        return LLMResult(
            text=resp.choices[0].message.content or "",
            provider=self.key,
            model=self.model,
            latency_ms=(time.perf_counter() - started) * 1000,
        )


class OllamaProvider:
    """Local inference. Plain HTTP so no extra dependency is needed."""

    key = "ollama"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or PROVIDERS["ollama"]["model"]
        self.host = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")

    def generate(self, system, user, *, temperature=0.7, max_tokens=4096) -> LLMResult:
        payload = json.dumps(
            {
                "model": self.model,
                "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
        ).encode()

        started = time.perf_counter()
        request = urllib.request.Request(
            f"{self.host}/api/chat", data=payload, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                body = json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ProviderError(f"ollama unreachable at {self.host}: {exc}") from exc

        return LLMResult(
            text=body.get("message", {}).get("content", ""),
            provider=self.key,
            model=self.model,
            latency_ms=(time.perf_counter() - started) * 1000,
        )


REGISTRY = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "deepseek": DeepSeekProvider,
    "ollama": OllamaProvider,
}


def build(provider_key: str, model: str | None = None):
    if provider_key not in REGISTRY:
        raise ProviderError(f"unknown provider '{provider_key}'")
    return REGISTRY[provider_key](model)
