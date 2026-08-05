"""Shared scaffolding for every agent in the laboratory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from ..config import LabSettings
from ..events import AGENTS, EventBus
from ..llm.router import Router
from ..memory.semantic import SemanticIndex
from ..memory.store import Store


@dataclass
class LabContext:
    """Everything an agent needs to do its job and be watched doing it."""

    router: Router
    bus: EventBus
    store: Store
    semantic: SemanticIndex
    settings: LabSettings


class Agent:
    key: str = "orchestrator"
    stage: str = "problem"

    def __init__(self, ctx: LabContext) -> None:
        self.ctx = ctx

    # -- identity -----------------------------------------------------------
    @property
    def meta(self) -> dict[str, str]:
        return AGENTS[self.key]

    @property
    def name(self) -> str:
        return self.meta["name"]

    # -- narration ----------------------------------------------------------
    def log(self, detail: str, stage: Optional[str] = None, **payload: Any) -> None:
        self.ctx.bus.log(self.key, stage or self.stage, detail, **payload)

    def think(self, detail: str, stage: Optional[str] = None, **payload: Any) -> None:
        self.ctx.bus.thought(self.key, stage or self.stage, detail, **payload)

    def artifact(self, title: str, payload: dict[str, Any], stage: Optional[str] = None) -> None:
        self.ctx.bus.artifact(self.key, stage or self.stage, title, payload)

    def emit(self, kind: str, *, stage: Optional[str] = None, **kwargs: Any) -> None:
        self.ctx.bus.emit(kind, agent=self.key, stage=stage or self.stage, **kwargs)

    # -- model access -------------------------------------------------------
    def call(self, task: str, context: dict[str, Any]) -> dict[str, Any]:
        provider = self.ctx.settings.provider_for(self.key)
        self.emit(
            "call_start",
            detail=f"consulting {self.ctx.router.provider_label(self.key)}",
            payload={"task": task, "provider": provider},
        )
        result = self.ctx.router.call(task, self.key, context)
        record = self.ctx.router.calls[-1] if self.ctx.router.calls else None
        if record and record.fell_back:
            self.emit(
                "fallback",
                detail=(
                    f"{provider} was unavailable — this step fell back to Simulation. "
                    f"({record.error})"
                ),
                payload={"provider": provider, "error": record.error},
            )
        return result

    # -- contract -----------------------------------------------------------
    def run(self, state: dict[str, Any]) -> dict[str, Any]:  # pragma: no cover - abstract
        raise NotImplementedError
