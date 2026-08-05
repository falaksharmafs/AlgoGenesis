"""LangGraph orchestration of the research workflow.

Every agent is a node. The edges are not a straight line: the Critic can send
work back to the Inventor, benchmarking feeds evolution, evolution feeds
memory, and memory feeds the next experiment's research. Nothing is skipped —
the stage list in :mod:`events` is the contract, and every stage emits its own
start and end so the interface can show the pipeline moving.
"""

from __future__ import annotations

import threading
import time
import traceback
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator, Optional

from langgraph.graph import END, StateGraph

from ..agents import (
    BenchmarkAgent,
    ComplexityAgent,
    CriticAgent,
    EvolutionAgent,
    ImplementationAgent,
    InventorAgent,
    LabContext,
    MemoryAgent,
    ProofAgent,
    ReporterAgent,
    ResearchAgent,
    select_champion,
)
from ..bench.datasets import detect_domain, describe_domain
from ..config import LabSettings
from ..events import STAGES, EventBus
from ..llm.router import Router
from ..memory.semantic import SemanticIndex
from ..memory.store import Store
from ..state import ExperimentState, new_experiment


@contextmanager
def stage_span(bus: EventBus, stage_id: str, agent: str) -> Iterator[None]:
    """Bracket a stage with start/end events so the pipeline view can animate."""
    meta = next((s for s in STAGES if s["id"] == stage_id), None)
    label = meta["label"] if meta else stage_id
    started = time.time()
    bus.emit("stage_start", agent=agent, stage=stage_id, title=label)
    try:
        yield
    finally:
        bus.emit(
            "stage_end",
            agent=agent,
            stage=stage_id,
            title=label,
            payload={"elapsed_s": round(time.time() - started, 2)},
        )


def build_graph(ctx: LabContext):
    """Wire the agents into the research workflow, loops included."""

    research = ResearchAgent(ctx)
    inventor = InventorAgent(ctx)
    critic = CriticAgent(ctx)
    complexity = ComplexityAgent(ctx)
    proof = ProofAgent(ctx)
    implementation = ImplementationAgent(ctx)
    benchmark = BenchmarkAgent(ctx)
    evolution = EvolutionAgent(ctx)
    memory = MemoryAgent(ctx)
    reporter = ReporterAgent(ctx)
    bus = ctx.bus

    # -- nodes --------------------------------------------------------------

    def node_problem(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "problem", "orchestrator"):
            spec = describe_domain(state["domain"])
            bus.log(
                "orchestrator",
                "problem",
                f"Experiment {state['id']} opened. Domain: {spec.label}.",
            )
            framing = ctx.router.call(
                "framing",
                "orchestrator",
                {"problem": state["problem"], "domain": state["domain"]},
            )
            bus.artifact("orchestrator", "problem", "Problem Framing", framing)
            for objective in framing.get("objectives", []):
                bus.thought("orchestrator", "problem", f"Objective: {objective}")
                time.sleep(0.05)
            for constraint in framing.get("constraints", []):
                bus.thought("orchestrator", "problem", f"Constraint: {constraint}")
                time.sleep(0.05)
            return {"framing": framing}

    def node_research(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "research", "research"):
            return research.run(state)

    def node_concepts(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "concepts", "research"):
            return research.map_concepts(state)

    def node_invention(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "invention", "inventor"):
            return inventor.run(state)

    def node_debate(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "debate", "critic"):
            return critic.run(state)

    def node_revise(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "invention", "inventor"):
            return inventor.revise(state)

    def node_design(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "design", "inventor"):
            result = select_champion(state)
            champion_id = result.get("champion_id", "")
            champ = next(
                (h for h in result.get("hypotheses", state.get("hypotheses", []))
                 if h["id"] == champion_id),
                None,
            )
            if champ:
                bus.emit(
                    "champion",
                    agent="inventor",
                    stage="design",
                    title=champ["name"],
                    detail=(
                        f"Selected for full analysis at {champ['confidence']:.0%} confidence"
                        + (f" after {champ['revision']} revision(s)." if champ.get("revision") else ".")
                    ),
                    payload=champ,
                )
            else:
                bus.emit(
                    "error",
                    agent="inventor",
                    stage="design",
                    detail="Every proposal was rejected. There is nothing to build.",
                )
            return result

    def node_complexity(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "complexity", "complexity"):
            return complexity.run(state)

    def node_proof(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "proof", "proof"):
            return proof.run(state)

    def node_implementation(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "implementation", "implementation"):
            return implementation.run(state)

    def node_benchmark(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "benchmark", "benchmark"):
            return benchmark.run(state)

    def node_analysis(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "analysis", "benchmark"):
            return benchmark.analyse(state)

    def node_evolution(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "evolution", "evolution"):
            return evolution.run(state)

    def node_memory(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "memory", "memory"):
            return memory.run(state)

    def node_report(state: ExperimentState) -> dict[str, Any]:
        with stage_span(bus, "report", "orchestrator"):
            return reporter.run(state)

    # -- the debate loop ----------------------------------------------------

    def after_debate(state: ExperimentState) -> str:
        """The Critic decides whether work goes back to the Inventor."""
        pending = [h for h in state.get("hypotheses", []) if h.get("status") == "needs_revision"]
        rounds = state.get("debate_round", 0)

        if pending and rounds < ctx.settings.max_debate_rounds:
            bus.emit(
                "debate_loop",
                agent="critic",
                stage="debate",
                title=f"Round {rounds + 1}",
                detail=(
                    f"{len(pending)} proposal(s) sent back to the Inventor. "
                    f"The debate continues."
                ),
                payload={"round": rounds + 1, "pending": len(pending)},
            )
            return "revise"

        if pending:
            bus.emit(
                "debate_loop",
                agent="critic",
                stage="debate",
                title="Debate closed",
                detail=(
                    f"Round limit reached with {len(pending)} proposal(s) still contested. "
                    f"Proceeding with what survived."
                ),
                payload={"round": rounds},
            )
        return "proceed"

    # -- assembly -----------------------------------------------------------

    graph = StateGraph(ExperimentState)

    # Node names are prefixed because LangGraph forbids a node sharing a name
    # with a state key, and several of our stages are also state fields.
    graph.add_node("n_problem", node_problem)
    graph.add_node("n_research", node_research)
    graph.add_node("n_concepts", node_concepts)
    graph.add_node("n_invention", node_invention)
    graph.add_node("n_debate", node_debate)
    graph.add_node("n_revise", node_revise)
    graph.add_node("n_design", node_design)
    graph.add_node("n_complexity", node_complexity)
    graph.add_node("n_proof", node_proof)
    graph.add_node("n_implementation", node_implementation)
    graph.add_node("n_benchmark", node_benchmark)
    graph.add_node("n_analysis", node_analysis)
    graph.add_node("n_evolution", node_evolution)
    graph.add_node("n_memory", node_memory)
    graph.add_node("n_report", node_report)

    graph.set_entry_point("n_problem")
    graph.add_edge("n_problem", "n_research")
    graph.add_edge("n_research", "n_concepts")
    graph.add_edge("n_concepts", "n_invention")
    graph.add_edge("n_invention", "n_debate")

    # The loop that makes this a laboratory rather than a pipeline.
    graph.add_conditional_edges(
        "n_debate", after_debate, {"revise": "n_revise", "proceed": "n_design"}
    )
    graph.add_edge("n_revise", "n_debate")

    graph.add_edge("n_design", "n_complexity")
    graph.add_edge("n_complexity", "n_proof")
    graph.add_edge("n_proof", "n_implementation")
    graph.add_edge("n_implementation", "n_benchmark")
    graph.add_edge("n_benchmark", "n_analysis")
    graph.add_edge("n_analysis", "n_evolution")
    graph.add_edge("n_evolution", "n_memory")
    graph.add_edge("n_memory", "n_report")
    graph.add_edge("n_report", END)

    return graph.compile()


# ---------------------------------------------------------------------------
# Running an experiment
# ---------------------------------------------------------------------------


@dataclass
class ExperimentRun:
    """A live experiment: its bus, its thread, and its eventual result."""

    state: ExperimentState
    bus: EventBus
    router: Router
    thread: Optional[threading.Thread] = None
    final_state: Optional[ExperimentState] = None
    error: Optional[str] = None
    started_at: float = field(default_factory=time.time)

    @property
    def running(self) -> bool:
        return bool(self.thread and self.thread.is_alive())

    @property
    def elapsed(self) -> float:
        return time.time() - self.started_at


def launch_experiment(
    problem: str,
    settings: LabSettings,
    *,
    pace: float = 1.0,
    domain: Optional[str] = None,
) -> ExperimentRun:
    """Start an experiment on a worker thread and return immediately.

    The caller owns the main thread and drains ``run.bus`` to render progress.
    Nothing in here ever touches the interface directly.
    """
    store = Store()
    bus = EventBus()
    router = Router(settings=settings, pace=pace)
    ctx = LabContext(
        router=router,
        bus=bus,
        store=store,
        semantic=SemanticIndex(),
        settings=settings,
    )

    resolved_domain = domain or detect_domain(problem)
    state = new_experiment(problem, resolved_domain)
    store.start_experiment(state)

    run = ExperimentRun(state=state, bus=bus, router=router)
    app = build_graph(ctx)

    def worker() -> None:
        try:
            final = app.invoke(state, config={"recursion_limit": 60})
            run.final_state = final

            provider_mix: dict[str, int] = {}
            for call in router.calls:
                provider_mix[call.provider] = provider_mix.get(call.provider, 0) + 1

            store.finish_experiment(final, status="complete", provider_mix=provider_mix)
            store.save_events(final["id"], [e.as_dict() for e in bus.history])
            bus.emit(
                "done",
                agent="orchestrator",
                stage="report",
                title="Experiment complete",
                detail=f"Finished in {run.elapsed:.1f}s.",
                payload={"experiment_id": final["id"]},
            )
        except Exception as exc:  # noqa: BLE001 - surface, never swallow
            run.error = f"{type(exc).__name__}: {exc}"
            bus.emit(
                "error",
                agent="orchestrator",
                stage="report",
                title="Experiment failed",
                detail=run.error,
                payload={"traceback": traceback.format_exc()[-2000:]},
            )
            try:
                store.finish_experiment(state, status="failed")
                store.save_events(state["id"], [e.as_dict() for e in bus.history])
            except Exception:  # pragma: no cover - best effort
                pass
            bus.emit("done", agent="orchestrator", stage="report", title="Halted")

    thread = threading.Thread(target=worker, name=f"algogenesis-{state['id']}", daemon=True)
    run.thread = thread
    thread.start()
    return run
