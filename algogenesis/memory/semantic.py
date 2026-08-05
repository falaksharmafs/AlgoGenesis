"""Semantic memory.

A hashed bag-of-character-ngrams index with cosine similarity. Deliberately
local: no embedding API call, no model download, no key. It is weaker than a
learned embedding and makes no pretence otherwise — it retrieves prior work
that shares vocabulary with the query, which is exactly what the Research
Agent needs when deciding whether the laboratory has been here before.
"""

from __future__ import annotations

import math
import re
import sqlite3
import zlib
from typing import Any, Optional

import numpy as np

from ..config import DB_PATH

DIMENSIONS = 512
_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    words = _TOKEN.findall((text or "").lower())
    grams: list[str] = list(words)
    # Character trigrams give partial credit for morphological variants
    # ("traversal" / "traverse") that whole-word matching would miss.
    for word in words:
        if len(word) > 4:
            grams.extend(word[i : i + 3] for i in range(len(word) - 2))
    return grams


def embed(text: str) -> np.ndarray:
    vector = np.zeros(DIMENSIONS, dtype=np.float32)
    grams = _tokens(text)
    if not grams:
        return vector
    counts: dict[int, float] = {}
    for gram in grams:
        # crc32, not hash(): Python randomises string hashing per process, which
        # would make every vector written before a restart unreadable after it.
        bucket = zlib.crc32(gram.encode("utf-8")) % DIMENSIONS
        counts[bucket] = counts.get(bucket, 0.0) + 1.0
    for bucket, count in counts.items():
        # Sublinear term weighting: a word repeated ten times is not ten times
        # as informative as a word seen once.
        vector[bucket] = 1.0 + math.log(count)
    norm = float(np.linalg.norm(vector))
    return vector / norm if norm > 0 else vector


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))


class SemanticIndex:
    """Embeddings over everything the laboratory has written down."""

    def __init__(self) -> None:
        self._conn_path = DB_PATH

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._conn_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        return conn

    def add(self, key: str, kind: str, ref_id: str, text: str) -> None:
        vector = embed(text)
        conn = self._connect()
        try:
            conn.execute(
                "INSERT OR REPLACE INTO embeddings (key, kind, ref_id, text, vector) "
                "VALUES (?,?,?,?,?)",
                (key, kind, ref_id, text[:4000], vector.tobytes()),
            )
            conn.commit()
        finally:
            conn.close()

    def search(
        self, query: str, limit: int = 5, kind: Optional[str] = None, threshold: float = 0.08
    ) -> list[dict[str, Any]]:
        target = embed(query)
        if not target.any():
            return []

        conn = self._connect()
        try:
            sql = "SELECT key, kind, ref_id, text, vector FROM embeddings"
            params: list[Any] = []
            if kind:
                sql += " WHERE kind = ?"
                params.append(kind)
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()

        scored: list[dict[str, Any]] = []
        for row in rows:
            vector = np.frombuffer(row["vector"], dtype=np.float32)
            if vector.shape[0] != DIMENSIONS:
                continue
            score = cosine(target, vector)
            if score >= threshold:
                scored.append(
                    {
                        "key": row["key"],
                        "kind": row["kind"],
                        "ref_id": row["ref_id"],
                        "text": row["text"],
                        "score": round(score, 4),
                    }
                )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:limit]

    def count(self) -> int:
        conn = self._connect()
        try:
            return int(conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0])
        finally:
            conn.close()
