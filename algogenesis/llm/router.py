"""Routes each agent's call to its preferred model, and degrades gracefully.

A laboratory that halts because one provider rate-limited is not a laboratory.
When a live call fails, the router records why and falls back to Simulation for
that step rather than failing the experiment — and the interface shows the
fallback, so a degraded run is never mistaken for a clean one.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from ..config import PROVIDERS, LabSettings
from ..sim.provider import SimulatedProvider
from . import providers as provider_registry
from .base import ProviderError, extract_json
from .prompts import system_for, user_for


@dataclass
class CallRecord:
    task: str
    agent: str
    provider: str
    model: str
    latency_ms: float
    tokens: int = 0
    fell_back: bool = False
    error: str = ""


@dataclass
class Router:
    settings: LabSettings
    pace: float = 1.0
    calls: list[CallRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._sim = SimulatedProvider(pace=self.pace)
        self._live_cache: dict[str, Any] = {}

    # -- introspection the UI uses ------------------------------------------
    @property
    def total_tokens(self) -> int:
        return sum(c.tokens for c in self.calls)

    @property
    def fallbacks(self) -> int:
        return sum(1 for c in self.calls if c.fell_back)

    def provider_label(self, agent: str) -> str:
        key = self.settings.provider_for(agent)
        return PROVIDERS.get(key, {}).get("label", key)

    # -- the one method agents use ------------------------------------------
    def call(self, task: str, agent: str, context: dict[str, Any]) -> dict[str, Any]:
        chosen = self.settings.provider_for(agent)

        if chosen == "simulated":
            started = time.perf_counter()
            result = self._sim.answer(task, context)
            self.calls.append(
                CallRecord(
                    task=task,
                    agent=agent,
                    provider="simulated",
                    model=self._sim.model,
                    latency_ms=(time.perf_counter() - started) * 1000,
                )
            )
            return result

        try:
            client = self._live_cache.get(chosen) or provider_registry.build(chosen)
            self._live_cache[chosen] = client
            result = client.generate(
                system_for(agent),
                user_for(task, context),
                temperature=self.settings.temperature,
                max_tokens=6000,
            )
            parsed = extract_json(result.text)
            if not isinstance(parsed, dict):
                raise ProviderError("expected a JSON object at the top level")
            self.calls.append(
                CallRecord(
                    task=task,
                    agent=agent,
                    provider=result.provider,
                    model=result.model,
                    latency_ms=result.latency_ms,
                    tokens=result.tokens,
                )
            )
            return parsed
        except (ProviderError, Exception) as exc:  # noqa: BLE001 - degrade, never crash
            started = time.perf_counter()
            result = self._sim.answer(task, context)
            self.calls.append(
                CallRecord(
                    task=task,
                    agent=agent,
                    provider="simulated",
                    model=self._sim.model,
                    latency_ms=(time.perf_counter() - started) * 1000,
                    fell_back=True,
                    error=f"{type(exc).__name__}: {exc}"[:400],
                )
            )
            return result
