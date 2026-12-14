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

GRADES = tuple(GRADE_LABELS)          # ('10', '11', '12') — ordered low → high
TRACKS = tuple(TRACK_LABELS)          # ('humanities', 'experimental', 'math_physics')


def grade_rank(grade) -> int:
    """Position of a grade in the 10 → 11 → 12 ladder; -1 when unknown."""
    try:
        return GRADES.index(str(grade))
    except ValueError:
        return -1


def accessible_grades(grade) -> tuple[str, ...]:
    """Cumulative access: this grade and every lower grade, same track only.

    ``'12'`` → 10, 11, 12; ``'11'`` → 10, 11; ``'10'`` → 10.
    Unknown grades get nothing.
    """
    rank = grade_rank(grade)
    return GRADES[:rank + 1] if rank >= 0 else ()


def valid_grade_track(grade, track) -> bool:
    return str(grade or '') in GRADE_LABELS and str(track or '') in TRACK_LABELS
