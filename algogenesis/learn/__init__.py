"""Learn Mode — every algorithm gets its own workspace."""

from .trace import Trace, TraceResult, run_trace
from .catalogue import (
    ALGORITHMS,
    AlgorithmEntry,
    categories,
    get_algorithm,
    search_algorithms,
)

__all__ = [
    "Trace",
    "TraceResult",
    "run_trace",
    "ALGORITHMS",
    "AlgorithmEntry",
    "categories",
    "get_algorithm",
    "search_algorithms",
]
