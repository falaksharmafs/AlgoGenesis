"""The laboratory nervous system.

Agents never talk to the UI directly. They emit typed events onto a bus; the
interface drains that bus and renders whatever the lab is doing right now.
That indirection is what lets the user watch the process instead of waiting
for an answer.
"""

from __future__ import annotations

import queue
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Iterator

# ---------------------------------------------------------------------------
# Stages — the fixed twelve-step research workflow. Nothing is ever skipped.
# ---------------------------------------------------------------------------

STAGES: list[dict[str, str]] = [
    {"id": "problem", "label": "Problem Framing", "agent": "orchestrator", "icon": "◈"},
    {"id": "research", "label": "Knowledge Retrieval", "agent": "research", "icon": "◍"},
    {"id": "concepts", "label": "Concept Mapping", "agent": "research", "icon": "◎"},
    {"id": "invention", "label": "Idea Generation", "agent": "inventor", "icon": "✦"},
    {"id": "debate", "label": "Multi-Agent Debate", "agent": "critic", "icon": "⚖"},
    {"id": "design", "label": "Algorithm Design", "agent": "inventor", "icon": "◆"},
    {"id": "complexity", "label": "Complexity Analysis", "agent": "complexity", "icon": "∑"},
    {"id": "proof", "label": "Correctness Review", "agent": "proof", "icon": "⊢"},
    {"id": "implementation", "label": "Code Generation", "agent": "implementation", "icon": "⌘"},
    {"id": "benchmark", "label": "Benchmark Execution", "agent": "benchmark", "icon": "▲"},
    {"id": "analysis", "label": "Performance Analysis", "agent": "benchmark", "icon": "◗"},
    {"id": "evolution", "label": "Mutation & Evolution", "agent": "evolution", "icon": "❖"},
    {"id": "memory", "label": "Knowledge Storage", "agent": "memory", "icon": "◫"},
    {"id": "report", "label": "Final Report", "agent": "orchestrator", "icon": "★"},
]

STAGE_INDEX = {s["id"]: i for i, s in enumerate(STAGES)}
STAGE_LABEL = {s["id"]: s["label"] for s in STAGES}


# ---------------------------------------------------------------------------
# Agents — each one is a character in the laboratory.
# ---------------------------------------------------------------------------

AGENTS: dict[str, dict[str, str]] = {
    "orchestrator": {
        "name": "Orchestrator",
        "glyph": "◈",
        "colour": "#6B7280",
        "role": "Runs the laboratory floor and keeps the workflow honest.",
    },
    "research": {
        "name": "Research Agent",
        "glyph": "◍",
        "colour": "#3B82F6",
        "role": "Reads the literature, extracts concepts, maps what is already known.",
    },
    "inventor": {
        "name": "Inventor Agent",
        "glyph": "✦",
        "colour": "#8B5CF6",
        "role": "Combines known ideas into approaches nobody asked for yet.",
    },
    "critic": {
        "name": "Critic Agent",
        "glyph": "⚖",
        "colour": "#EF4444",
        "role": "Tries to destroy every proposal before reality does.",
    },
    "complexity": {
        "name": "Complexity Agent",
        "glyph": "∑",
        "colour": "#0EA5E9",
        "role": "Bounds the cost — time, space, best, average and worst.",
    },
    "proof": {
        "name": "Proof Agent",
        "glyph": "⊢",
        "colour": "#14B8A6",
        "role": "Argues correctness, states assumptions, admits uncertainty.",
    },
    "implementation": {
        "name": "Implementation Agent",
        "glyph": "⌘",
        "colour": "#F59E0B",
        "role": "Turns an idea into benchmark-ready code in four languages.",
    },
    "benchmark": {
        "name": "Benchmark Agent",
        "glyph": "▲",
        "colour": "#22C55E",
        "role": "Actually runs the code and measures what really happens.",
    },
    "evolution": {
        "name": "Evolution Agent",
        "glyph": "❖",
        "colour": "#EC4899",
        "role": "Mutates winners, breeds descendants, keeps the strongest.",
    },
    "memory": {
        "name": "Memory Agent",
        "glyph": "◫",
        "colour": "#64748B",
        "role": "Remembers every experiment, forever.",
    },
}


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

#: Event kinds the interface knows how to render.
#:   stage_start / stage_end  — pipeline progression
#:   log                      — a line in the live research feed
#:   thought                  — an agent reasoning out loud
#:   artifact                 — an inspectable object was produced
#:   kg_node / kg_edge        — the knowledge graph grew
#:   hypothesis / critique    — the debate
#:   bench_point              — a single measured data point
#:   mutation                 — evolution tree grew
#:   error / done             — terminal signals
EventKind = str


@dataclass
class Event:
    kind: EventKind
    agent: str = "orchestrator"
    stage: str = "problem"
    title: str = ""
    detail: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def agent_meta(self) -> dict[str, str]:
        return AGENTS.get(self.agent, AGENTS["orchestrator"])


class EventBus:
    """A thread-safe conduit between the running pipeline and the interface.

    The pipeline runs on a worker thread and only ever calls :meth:`emit`.
    The Streamlit script owns the main thread and only ever calls :meth:`drain`.
    No Streamlit API is ever touched off-thread, which is what keeps this stable.
    """

    def __init__(self) -> None:
        self._q: "queue.Queue[Event]" = queue.Queue()
        self.history: list[Event] = []
        self.finished = False

    # -- producer side ------------------------------------------------------
    def emit(self, kind: EventKind, **kwargs: Any) -> Event:
        event = Event(kind=kind, **kwargs)
        self._q.put(event)
        return event

    def log(self, agent: str, stage: str, detail: str, **payload: Any) -> Event:
        return self.emit("log", agent=agent, stage=stage, detail=detail, payload=payload)

    def thought(self, agent: str, stage: str, detail: str, **payload: Any) -> Event:
        return self.emit("thought", agent=agent, stage=stage, detail=detail, payload=payload)

    def artifact(self, agent: str, stage: str, title: str, payload: dict[str, Any]) -> Event:
        return self.emit("artifact", agent=agent, stage=stage, title=title, payload=payload)

    # -- consumer side ------------------------------------------------------
    def drain(self, max_events: int = 400) -> list[Event]:
        """Pull everything currently pending without blocking."""
        out: list[Event] = []
        for _ in range(max_events):
            try:
                event = self._q.get_nowait()
            except queue.Empty:
                break
            self.history.append(event)
            if event.kind in {"done", "error"}:
                self.finished = True
            out.append(event)
        return out

    def stream(self, poll: float = 0.08) -> Iterator[Event]:
        """Block until the pipeline finishes, yielding events as they land."""
        while not self.finished:
            batch = self.drain()
            if not batch:
                time.sleep(poll)
                continue
            for event in batch:
                yield event
        for event in self.drain():
            yield event


class NullBus(EventBus):
    """A bus that swallows everything — handy for tests and headless runs."""

    def emit(self, kind: EventKind, **kwargs: Any) -> Event:  # pragma: no cover
        return Event(kind=kind, **kwargs)
