"""Importing this package registers every catalogued problem."""

from . import arrays  # noqa: F401
from . import pointers  # noqa: F401

__all__ = ["arrays", "pointers"]
