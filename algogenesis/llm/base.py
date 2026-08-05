"""Provider-agnostic completion contract.

Swapping a model must never require touching the workflow, so every provider
collapses to one method: text in, text out, plus the metadata the UI shows.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Protocol


class ProviderError(RuntimeError):
    """Raised when a provider is unavailable or returns nothing usable."""


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class Provider(Protocol):
    key: str
    model: str

    def generate(
        self, system: str, user: str, *, temperature: float = 0.7, max_tokens: int = 4096
    ) -> LLMResult:  # pragma: no cover - protocol
        ...


# ---------------------------------------------------------------------------
# JSON coaxing
# ---------------------------------------------------------------------------

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text: str) -> Any:
    """Pull the first JSON value out of a model response.

    Models wrap JSON in prose or fences often enough that failing on the first
    ``json.loads`` would make the lab feel fragile for no good reason.
    """
    text = (text or "").strip()
    if not text:
        raise ProviderError("empty response")

    candidates: list[str] = []
    fenced = _FENCE.search(text)
    if fenced:
        candidates.append(fenced.group(1))
    candidates.append(text)

    # Fall back to the outermost balanced object/array in the response.
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        end = text.rfind(closer)
        if start != -1 and end > start:
            candidates.append(text[start : end + 1])

    for candidate in candidates:
        candidate = candidate.strip()
        if not candidate:
            continue
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            # Trailing commas are the single most common malformation.
            repaired = re.sub(r",\s*([}\]])", r"\1", candidate)
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                continue

    raise ProviderError("response contained no parseable JSON")
