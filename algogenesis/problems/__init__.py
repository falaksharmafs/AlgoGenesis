"""The problem catalogue and submission intake."""

from .base import (
    Approach,
    DIFFICULTIES,
    FAMILIES,
    Problem,
    REGISTRY,
    all_problems,
    by_family,
    get,
    register,
    search,
    stats,
)
from .intake import IntakeReport, build_module, inspect_source

# Importing the catalogue package is what populates REGISTRY.
from . import catalogue  # noqa: E402,F401

__all__ = [
    "Approach",
    "DIFFICULTIES",
    "FAMILIES",
    "Problem",
    "REGISTRY",
    "all_problems",
    "by_family",
    "get",
    "register",
    "search",
    "stats",
    "IntakeReport",
    "build_module",
    "inspect_source",
    "catalogue",
]
