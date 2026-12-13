"""Backwards-compatible import path for the mathematics system prompt.

The prompt now lives in ``subjects/math/prompts.py``. Each subject package
carries its own prompt; this module re-exports the mathematics one.
"""
from __future__ import annotations

from subjects.math.prompts import SYSTEM_PROMPT  # noqa: F401

__all__ = ["SYSTEM_PROMPT"]
