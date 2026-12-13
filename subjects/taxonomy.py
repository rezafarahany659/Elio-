"""Shared grade/track taxonomy for every subject package.

Grades and tracks are properties of the Iranian upper-secondary system, not of
a single textbook, so they live in one place and each registry re-exports them.
"""
from __future__ import annotations

TRACK_LABELS = {
    'humanities': 'علوم انسانی',
    'experimental': 'علوم تجربی',
    'math_physics': 'ریاضی‌فیزیک',
}

GRADE_LABELS = {'10': 'دهم', '11': 'یازدهم', '12': 'دوازدهم'}

SHARED_LABEL = 'مشترک علوم تجربی و ریاضی‌فیزیک'

# A textbook is shared by several tracks when its 'tracks' list holds more than
# one entry. Each subject may need its own wording for that case.
SHARED_LABELS = {
    'math': SHARED_LABEL,
    'adabiat': 'علوم انسانی',
}
