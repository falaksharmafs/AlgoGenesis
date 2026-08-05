"""Long-term memory: every experiment, artifact and measurement, kept forever.

Connections are opened per operation rather than shared, because the research
pipeline writes from a worker thread while the interface reads from the main
one. SQLite in WAL mode handles that cleanly; a shared connection would not.
"""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Iterator, Optional

from ..config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS experiments (
    id            TEXT PRIMARY KEY,
    problem       TEXT NOT NULL,
    domain        TEXT NOT NULL,
    status        TEXT NOT NULL,
    created_at    REAL NOT NULL,
    finished_at   REAL,
    duration_s    REAL,
    champion_id   TEXT,
    champion_name TEXT,
    mean_speedup  REAL,
    verdict       TEXT,
    generations   INTEGER DEFAULT 0,
    rejected      INTEGER DEFAULT 0,
    provider_mix  TEXT,
    report_json   TEXT,
    state_json    TEXT
);

CREATE TABLE IF NOT EXISTS algorithms (
    id              TEXT PRIMARY KEY,
    experiment_id   TEXT NOT NULL,
    name            TEXT NOT NULL,
    generation      INTEGER DEFAULT 0,
    parent_id       TEXT,
    mutation        TEXT,
    status          TEXT,
    idea            TEXT,
    fitness         REAL,
    mean_speedup    REAL,
    correct         INTEGER,
    peak_kb         REAL,
    complexity_json TEXT,
    code_json       TEXT,
    benchmark_json  TEXT,
    created_at      REAL NOT NULL,
    FOREIGN KEY (experiment_id) REFERENCES experiments(id)
);

CREATE TABLE IF NOT EXISTS bench_points (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    algorithm_id TEXT NOT NULL,
    size         INTEGER NOT NULL,
    candidate_ms REAL,
    baseline_ms  REAL,
    speedup      REAL,
    peak_kb      REAL,
    correct      INTEGER
);

CREATE TABLE IF NOT EXISTS kg_nodes (
    name       TEXT PRIMARY KEY,
    kind       TEXT,
    note       TEXT,
    weight     INTEGER DEFAULT 1,
    first_seen REAL,
    last_seen  REAL
);

CREATE TABLE IF NOT EXISTS kg_edges (
    source   TEXT NOT NULL,
    target   TEXT NOT NULL,
    relation TEXT NOT NULL,
    weight   INTEGER DEFAULT 1,
    PRIMARY KEY (source, target, relation)
);

CREATE TABLE IF NOT EXISTS events (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_id TEXT NOT NULL,
    ts            REAL NOT NULL,
    kind          TEXT,
    agent         TEXT,
    stage         TEXT,
    title         TEXT,
    detail        TEXT,
    payload_json  TEXT
);

CREATE TABLE IF NOT EXISTS references_seen (
    key        TEXT PRIMARY KEY,
    title      TEXT,
    authors    TEXT,
    year       TEXT,
    venue      TEXT,
    kind       TEXT,
    note       TEXT,
    times_seen INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS reviews (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_slug  TEXT NOT NULL,
    problem_title TEXT,
    created_at    REAL NOT NULL,
    verdict       TEXT,
    headline      TEXT,
    correct       INTEGER,
    vs_optimal    REAL,
    measured      TEXT,
    code          TEXT,
    payload_json  TEXT
);

CREATE TABLE IF NOT EXISTS embeddings (
    key        TEXT PRIMARY KEY,
    kind       TEXT,
    ref_id     TEXT,
    text       TEXT,
    vector     BLOB
);

CREATE INDEX IF NOT EXISTS idx_reviews_slug   ON reviews(problem_slug);
CREATE INDEX IF NOT EXISTS idx_alg_experiment ON algorithms(experiment_id);
CREATE INDEX IF NOT EXISTS idx_points_alg     ON bench_points(algorithm_id);
CREATE INDEX IF NOT EXISTS idx_events_exp     ON events(experiment_id);
"""


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with _connect() as conn:
        conn.executescript(SCHEMA)


def _dumps(value: Any) -> str:
    return json.dumps(value, default=str)


def _loads(value: Optional[str], fallback: Any = None) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


class Store:
    """Everything the laboratory remembers."""

    def __init__(self) -> None:
        init_db()

    # -- experiments --------------------------------------------------------

    def start_experiment(self, state: dict[str, Any]) -> None:
        with _connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO experiments
                   (id, problem, domain, status, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    state["id"],
                    state["problem"],
                    state["domain"],
                    "running",
                    state.get("created_at", time.time()),
                ),
            )

    def finish_experiment(
        self,
        state: dict[str, Any],
        *,
        status: str = "complete",
        provider_mix: Optional[dict[str, int]] = None,
    ) -> None:
        report = state.get("report", {})
        analysis = state.get("analysis", {})
        champ = next(
            (h for h in state.get("hypotheses", []) if h["id"] == state.get("champion_id")),
            {},
        )
        bench = champ.get("benchmark") or {}
        finished = time.time()

        with _connect() as conn:
            conn.execute(
                """UPDATE experiments SET
                     status = ?, finished_at = ?, duration_s = ?,
                     champion_id = ?, champion_name = ?, mean_speedup = ?,
                     verdict = ?, generations = ?, rejected = ?,
                     provider_mix = ?, report_json = ?, state_json = ?
                   WHERE id = ?""",
                (
                    status,
                    finished,
                    finished - state.get("created_at", finished),
                    state.get("champion_id"),
                    champ.get("name"),
                    bench.get("mean_speedup"),
                    analysis.get("verdict"),
                    state.get("generation", 0),
                    sum(1 for h in state.get("hypotheses", []) if h.get("status") == "rejected"),
                    _dumps(provider_mix or {}),
                    _dumps(report),
                    _dumps(state),
                    state["id"],
                ),
            )

    def list_experiments(self, limit: int = 100) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                "SELECT * FROM experiments ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_experiment(self, experiment_id: str) -> Optional[dict[str, Any]]:
        with _connect() as conn:
            row = conn.execute(
                "SELECT * FROM experiments WHERE id = ?", (experiment_id,)
            ).fetchone()
        if not row:
            return None
        record = dict(row)
        record["report"] = _loads(record.get("report_json"), {})
        record["state"] = _loads(record.get("state_json"), {})
        return record

    # -- algorithms ---------------------------------------------------------

    def save_algorithm(self, experiment_id: str, hyp: dict[str, Any]) -> None:
        bench = hyp.get("benchmark") or {}
        with _connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO algorithms
                   (id, experiment_id, name, generation, parent_id, mutation, status,
                    idea, fitness, mean_speedup, correct, peak_kb,
                    complexity_json, code_json, benchmark_json, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    hyp["id"],
                    experiment_id,
                    hyp.get("name", ""),
                    hyp.get("generation", 0),
                    hyp.get("parent_id"),
                    hyp.get("mutation", ""),
                    hyp.get("status", ""),
                    hyp.get("idea", ""),
                    hyp.get("fitness"),
                    bench.get("mean_speedup"),
                    1 if bench.get("correct") else 0,
                    bench.get("peak_kb"),
                    _dumps(hyp.get("complexity", {})),
                    _dumps(hyp.get("code", {})),
                    _dumps(bench),
                    time.time(),
                ),
            )
            for point in bench.get("points", []) or []:
                conn.execute(
                    """INSERT INTO bench_points
                       (algorithm_id, size, candidate_ms, baseline_ms, speedup, peak_kb, correct)
                       VALUES (?,?,?,?,?,?,?)""",
                    (
                        hyp["id"],
                        point.get("size"),
                        point.get("candidate_ms"),
                        point.get("baseline_ms"),
                        point.get("speedup"),
                        point.get("peak_kb"),
                        1 if point.get("correct") else 0,
                    ),
                )

    def leaderboard(self, limit: int = 20, domain: Optional[str] = None) -> list[dict[str, Any]]:
        query = """
            SELECT a.*, e.problem, e.domain
            FROM algorithms a JOIN experiments e ON a.experiment_id = e.id
            WHERE a.correct = 1 AND a.mean_speedup IS NOT NULL
        """
        params: list[Any] = []
        if domain:
            query += " AND e.domain = ?"
            params.append(domain)
        query += " ORDER BY a.mean_speedup DESC LIMIT ?"
        params.append(limit)
        with _connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def algorithms_for(self, experiment_id: str) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                "SELECT * FROM algorithms WHERE experiment_id = ? ORDER BY generation, created_at",
                (experiment_id,),
            ).fetchall()
        out = []
        for row in rows:
            record = dict(row)
            record["complexity"] = _loads(record.get("complexity_json"), {})
            record["code"] = _loads(record.get("code_json"), {})
            record["benchmark"] = _loads(record.get("benchmark_json"), {})
            out.append(record)
        return out

    def lineage(self, limit: int = 400) -> list[dict[str, Any]]:
        """Every algorithm ever bred, for the evolution tree."""
        with _connect() as conn:
            rows = conn.execute(
                """SELECT a.*, e.problem, e.domain
                   FROM algorithms a JOIN experiments e ON a.experiment_id = e.id
                   ORDER BY a.created_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # -- knowledge graph ----------------------------------------------------

    def upsert_node(self, name: str, kind: str = "concept", note: str = "") -> bool:
        """Returns True when the concept is new to the laboratory."""
        now = time.time()
        with _connect() as conn:
            existing = conn.execute("SELECT weight FROM kg_nodes WHERE name = ?", (name,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE kg_nodes SET weight = weight + 1, last_seen = ? WHERE name = ?",
                    (now, name),
                )
                return False
            conn.execute(
                "INSERT INTO kg_nodes (name, kind, note, weight, first_seen, last_seen) "
                "VALUES (?,?,?,1,?,?)",
                (name, kind, note, now, now),
            )
            return True

    def upsert_edge(self, source: str, target: str, relation: str) -> bool:
        with _connect() as conn:
            existing = conn.execute(
                "SELECT weight FROM kg_edges WHERE source=? AND target=? AND relation=?",
                (source, target, relation),
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE kg_edges SET weight = weight + 1 "
                    "WHERE source=? AND target=? AND relation=?",
                    (source, target, relation),
                )
                return False
            conn.execute(
                "INSERT INTO kg_edges (source, target, relation, weight) VALUES (?,?,?,1)",
                (source, target, relation),
            )
            return True

    def knowledge_graph(self) -> dict[str, list[dict[str, Any]]]:
        with _connect() as conn:
            nodes = [dict(r) for r in conn.execute("SELECT * FROM kg_nodes").fetchall()]
            edges = [dict(r) for r in conn.execute("SELECT * FROM kg_edges").fetchall()]
        return {"nodes": nodes, "edges": edges}

    # -- references ---------------------------------------------------------

    def record_reference(self, ref: dict[str, Any]) -> None:
        key = f"{ref.get('title','')}|{ref.get('year','')}".lower()[:200]
        with _connect() as conn:
            existing = conn.execute(
                "SELECT times_seen FROM references_seen WHERE key = ?", (key,)
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE references_seen SET times_seen = times_seen + 1 WHERE key = ?", (key,)
                )
                return
            conn.execute(
                """INSERT INTO references_seen (key, title, authors, year, venue, kind, note)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    key,
                    ref.get("title", ""),
                    ref.get("authors", ""),
                    ref.get("year", ""),
                    ref.get("venue", ""),
                    ref.get("kind", "paper"),
                    ref.get("note", ""),
                ),
            )

    def references(self, limit: int = 200) -> list[dict[str, Any]]:
        with _connect() as conn:
            return [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM references_seen ORDER BY times_seen DESC, title LIMIT ?",
                    (limit,),
                ).fetchall()
            ]

    # -- events -------------------------------------------------------------

    def save_events(self, experiment_id: str, events: list[dict[str, Any]]) -> None:
        if not events:
            return
        with _connect() as conn:
            conn.executemany(
                """INSERT INTO events
                   (experiment_id, ts, kind, agent, stage, title, detail, payload_json)
                   VALUES (?,?,?,?,?,?,?,?)""",
                [
                    (
                        experiment_id,
                        e.get("ts", time.time()),
                        e.get("kind"),
                        e.get("agent"),
                        e.get("stage"),
                        e.get("title"),
                        e.get("detail"),
                        _dumps(e.get("payload", {})),
                    )
                    for e in events
                ],
            )

    def events_for(self, experiment_id: str, limit: int = 2000) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE experiment_id = ? ORDER BY id LIMIT ?",
                (experiment_id, limit),
            ).fetchall()
        out = []
        for row in rows:
            record = dict(row)
            record["payload"] = _loads(record.get("payload_json"), {})
            out.append(record)
        return out

    def recent_activity(self, limit: int = 40) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                """SELECT ev.*, e.problem FROM events ev
                   JOIN experiments e ON ev.experiment_id = e.id
                   WHERE ev.kind IN ('stage_start','artifact','verdict','discovery')
                   ORDER BY ev.id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # -- submitted solution reviews -----------------------------------------

    def record_review(self, review: dict[str, Any]) -> None:
        fit = review.get("fit") or {}
        with _connect() as conn:
            conn.execute(
                """INSERT INTO reviews
                   (problem_slug, problem_title, created_at, verdict, headline,
                    correct, vs_optimal, measured, code, payload_json)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    review.get("problem_slug", ""),
                    review.get("problem_title", ""),
                    time.time(),
                    review.get("verdict", ""),
                    review.get("headline", ""),
                    1 if review.get("correct") else 0,
                    review.get("vs_optimal"),
                    fit.get("best", ""),
                    (review.get("code") or "")[:20000],
                    _dumps(review),
                ),
            )

    def reviews(self, limit: int = 50, problem_slug: Optional[str] = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM reviews"
        params: list[Any] = []
        if problem_slug:
            query += " WHERE problem_slug = ?"
            params.append(problem_slug)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        with _connect() as conn:
            rows = conn.execute(query, params).fetchall()
        out = []
        for row in rows:
            record = dict(row)
            record["payload"] = _loads(record.get("payload_json"), {})
            out.append(record)
        return out

    def practice_stats(self) -> dict[str, Any]:
        with _connect() as conn:
            row = conn.execute(
                """SELECT COUNT(*) AS total,
                          COUNT(DISTINCT problem_slug) AS attempted,
                          SUM(CASE WHEN correct = 1 THEN 1 ELSE 0 END) AS correct,
                          SUM(CASE WHEN verdict = 'optimal' THEN 1 ELSE 0 END) AS optimal
                   FROM reviews"""
            ).fetchone()
        record = dict(row) if row else {}
        return {key: (value or 0) for key, value in record.items()}

    # -- aggregate signals for Mission Control ------------------------------

    def stats(self) -> dict[str, Any]:
        with _connect() as conn:
            def scalar(sql: str, default: Any = 0) -> Any:
                value = conn.execute(sql).fetchone()[0]
                return default if value is None else value

            return {
                "experiments": scalar("SELECT COUNT(*) FROM experiments"),
                "running": scalar("SELECT COUNT(*) FROM experiments WHERE status='running'"),
                "algorithms": scalar("SELECT COUNT(*) FROM algorithms"),
                "verified": scalar("SELECT COUNT(*) FROM algorithms WHERE correct=1"),
                "discoveries": scalar(
                    "SELECT COUNT(*) FROM algorithms WHERE correct=1 AND mean_speedup > 1.15"
                ),
                "concepts": scalar("SELECT COUNT(*) FROM kg_nodes"),
                "connections": scalar("SELECT COUNT(*) FROM kg_edges"),
                "papers": scalar("SELECT COUNT(*) FROM references_seen"),
                "benchmark_runs": scalar("SELECT COUNT(*) FROM bench_points"),
                "best_speedup": scalar(
                    "SELECT MAX(mean_speedup) FROM algorithms WHERE correct=1", 0.0
                ),
                "total_compute_s": scalar("SELECT COALESCE(SUM(duration_s),0) FROM experiments", 0.0),
            }

    def growth_series(self) -> list[dict[str, Any]]:
        """Cumulative knowledge growth, for the dashboard sparkline."""
        with _connect() as conn:
            rows = conn.execute(
                "SELECT created_at, mean_speedup, correct FROM algorithms ORDER BY created_at"
            ).fetchall()
        series, count = [], 0
        for row in rows:
            count += 1
            series.append(
                {
                    "t": row["created_at"],
                    "algorithms": count,
                    "speedup": row["mean_speedup"] or 0.0,
                    "correct": bool(row["correct"]),
                }
            )
        return series

    # -- prior knowledge, fed back into future research ---------------------

    def prior_work(self, domain: str, limit: int = 5) -> list[dict[str, Any]]:
        with _connect() as conn:
            rows = conn.execute(
                """SELECT a.name, a.idea, a.mean_speedup, a.mutation, e.problem
                   FROM algorithms a JOIN experiments e ON a.experiment_id = e.id
                   WHERE e.domain = ? AND a.correct = 1
                   ORDER BY a.mean_speedup DESC LIMIT ?""",
                (domain, limit),
            ).fetchall()
        return [dict(r) for r in rows]
