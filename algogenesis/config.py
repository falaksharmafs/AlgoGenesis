"""Runtime configuration: paths, model routing, provider credentials.

Everything here is resolved lazily so the laboratory boots with zero setup.
With no API keys present the platform runs in Simulation mode: the reasoning is
scripted and deterministic, but the benchmarks are genuinely executed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:  # optional convenience, never required
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional
    pass

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "algogenesis.db"
WORKSPACE = DATA_DIR / "workspace"

DATA_DIR.mkdir(exist_ok=True)
WORKSPACE.mkdir(exist_ok=True)


# --------------------------------------------------------------------------
# Providers
# --------------------------------------------------------------------------

#: provider key -> (env var, default model, human label, specialisation)
PROVIDERS: dict[str, dict[str, str]] = {
    "simulated": {
        "env": "",
        "model": "algogenesis-sim-1",
        "label": "Simulation",
        "skill": "Deterministic scripted reasoning. No keys, no cost.",
    },
    "anthropic": {
        "env": "ANTHROPIC_API_KEY",
        "model": "claude-opus-5",
        "label": "Claude",
        "skill": "Long-form reasoning, critique, large context.",
    },
    "openai": {
        "env": "OPENAI_API_KEY",
        "model": "gpt-5",
        "label": "OpenAI GPT",
        "skill": "Structured reasoning and code generation.",
    },
    "gemini": {
        "env": "GOOGLE_API_KEY",
        "model": "gemini-2.5-pro",
        "label": "Gemini",
        "skill": "Research and large document understanding.",
    },
    "deepseek": {
        "env": "DEEPSEEK_API_KEY",
        "model": "deepseek-reasoner",
        "label": "DeepSeek",
        "skill": "Mathematical reasoning and code.",
    },
    "ollama": {
        "env": "OLLAMA_HOST",
        "model": "qwen2.5-coder",
        "label": "Local (Ollama)",
        "skill": "Offline inference, fast experimentation.",
    },
}

#: Which provider each agent prefers, in order. First available wins.
DEFAULT_ROUTING: dict[str, list[str]] = {
    "orchestrator": ["anthropic", "openai", "gemini", "simulated"],
    "research": ["gemini", "anthropic", "openai", "simulated"],
    "inventor": ["anthropic", "openai", "gemini", "simulated"],
    "critic": ["anthropic", "openai", "deepseek", "simulated"],
    "complexity": ["deepseek", "anthropic", "openai", "simulated"],
    "proof": ["anthropic", "deepseek", "openai", "simulated"],
    "implementation": ["openai", "deepseek", "anthropic", "simulated"],
    "evolution": ["anthropic", "openai", "simulated"],
    "memory": ["simulated"],
}


def available_providers() -> list[str]:
    """Providers whose credentials are actually present."""
    live = ["simulated"]
    for key, meta in PROVIDERS.items():
        if key == "simulated":
            continue
        env = meta["env"]
        if env and os.getenv(env):
            live.append(key)
    return live


def has_live_provider() -> bool:
    return len(available_providers()) > 1


@dataclass
class LabSettings:
    """User-tunable laboratory parameters."""

    hypotheses_per_round: int = 3
    max_debate_rounds: int = 3
    mutations_per_generation: int = 3
    generations: int = 2
    #: None means "use whatever sweep the domain defines for itself", which is
    #: the right default — a quadratic baseline cannot take a graph-sized input.
    benchmark_sizes: Optional[tuple[int, ...]] = None
    benchmark_timeout_s: float = 25.0
    routing: dict[str, list[str]] = field(default_factory=lambda: dict(DEFAULT_ROUTING))
    force_simulation: bool = False
    temperature: float = 0.7

    def provider_for(self, agent: str) -> str:
        if self.force_simulation:
            return "simulated"
        live = available_providers()
        for candidate in self.routing.get(agent, ["simulated"]):
            if candidate in live:
                return candidate
        return "simulated"


DEFAULT_SETTINGS = LabSettings()
