"""Backwards-compatible import path for the mathematics book registry.

The registry itself now lives in ``subjects/math/registry.py`` so that several
subjects can share one diagnostic engine. This module only re-exports it, so
older imports (``from math_engine import ...``) keep working unchanged.
"""
from __future__ import annotations

from subjects.math.registry import (  # noqa: F401
    BOOKS,
    GRADE_LABELS,
    SHARED_LABEL,
    TRACK_LABELS,
    all_books,
    book_outline_text,
    eligible_books,
    get_any_course,
    get_catalog_stats,
    get_course,
)

__all__ = [
    "BOOKS", "TRACK_LABELS", "GRADE_LABELS", "SHARED_LABEL", "eligible_books",
    "all_books", "get_course", "get_any_course", "book_outline_text",
    "get_catalog_stats",
]
