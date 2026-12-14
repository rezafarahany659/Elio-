"""Biology (زیست‌شناسی) registry — 3 textbooks, علوم تجربی only.

  • B01 — زیست‌شناسی (۱) دهم: دنیای زنده ← بدن انسان و جانوری ← گیاهی — 7 فصل
  • B02 — زیست‌شناسی (۲) یازدهم: تنظیم عصبی ← ایمنی ← ژنتیک ← گیاهی — 9 فصل
  • B03 — زیست‌شناسی (۳) دوازدهم: مولکولی ← ژنتیک ← انرژی ← زیست‌فناوری — 8 فصل

زیست‌شناسی is detail-bound: exam questions hang on the exact wording of the
book, its figures and its tables.  The three books are one continuous
sequence (دهم and یازدهم build the body-and-plant base that دوازدهم's
molecular, genetic and energy chapters analyse), so the prompt asks for
downward probing when a gap looks foundational.
"""

from __future__ import annotations

from subjects import common as _common
from subjects.taxonomy import accessible_grades

GRADE_LABELS = {"10": "دهم", "11": "یازدهم", "12": "دوازدهم"}
TRACK_LABELS = {
    "experimental": "علوم تجربی", "math_physics": "ریاضی‌فیزیک", "humanities": "علوم انسانی",
}
EXP_TRACKS = {"experimental"}

BOOKS: list[dict] = [
    # ── زیست‌شناسی (۱) · پایهٔ دهم · تجربی ───────────────────────────
    {
        "book_id": "B01", "book_code": "110216",
        "title": "زیست‌شناسی (۱) — علوم تجربی",
        "grade": "10", "tracks": sorted(EXP_TRACKS),
        "outline": [
            {"chapter": "فصل اول: دنیای زنده", "lessons": [
                "زیست‌شناسی؛ دانشی از جنس زندگی",
                "گسترهٔ حیات",
                "یاخته و بافت در بدن انسان",
            ]},
            {"chapter": "فصل دوم: گوارش و جذب مواد"},
            {"chapter": "فصل سوم: تبادل گازی"},
            {"chapter": "فصل چهارم: گردش مواد در بدن"},
            {"chapter": "فصل پنجم: تنظیم اسمزی و دفع مواد زائد"},
            {"chapter": "فصل ششم: از یاخته تا گیاه"},
            {"chapter": "فصل هفتم: جذب و انتقال مواد در گیاهان"},
        ],
    },
    # ── زیست‌شناسی (۲) · پایهٔ یازدهم · تجربی ─────────────────────────
    {
        "book_id": "B02", "book_code": "111216",
        "title": "زیست‌شناسی (۲) — علوم تجربی",
        "grade": "11", "tracks": sorted(EXP_TRACKS),
        "outline": [
            {"chapter": "فصل اول: تنظیم عصبی"},
            {"chapter": "فصل دوم: حواس"},
            {"chapter": "فصل سوم: دستگاه حرکتی"},
            {"chapter": "فصل چهارم: تنظیم شیمیایی"},
            {"chapter": "فصل پنجم: ایمنی"},
            {"chapter": "فصل ششم: تقسیم یاخته"},
            {"chapter": "فصل هفتم: تولید مثل"},
            {"chapter": "فصل هشتم: تولید مثل نهان‌دانگان"},
            {"chapter": "فصل نهم: پاسخ گیاهان به محرک‌ها"},
        ],
    },
    # ── زیست‌شناسی (۳) · پایهٔ دوازدهم · تجربی ────────────────────────
    {
        "book_id": "B03", "book_code": "112216",
        "title": "زیست‌شناسی (۳) — علوم تجربی",
        "grade": "12", "tracks": sorted(EXP_TRACKS),
        "outline": [
            {"chapter": "فصل اول: مولکول‌های اطلاعاتی"},
            {"chapter": "فصل دوم: جریان اطلاعات در یاخته"},
            {"chapter": "فصل سوم: انتقال اطلاعات در نسل‌ها"},
            {"chapter": "فصل چهارم: تغییر در اطلاعات وراثتی"},
            {"chapter": "فصل پنجم: از ماده به انرژی"},
            {"chapter": "فصل ششم: از انرژی به ماده"},
            {"chapter": "فصل هفتم: فناوری‌های نوین زیستی"},
            {"chapter": "فصل هشتم: رفتارهای جانوران"},
        ],
    },
]


def eligible_books(grade: str, track: str) -> list[dict]:
    return [b for b in BOOKS if b["grade"] in accessible_grades(grade) and track in b["tracks"]]


def all_books() -> list[dict]:
    return list(BOOKS)


def get_course(book_id: str, grade: str, track: str) -> dict | None:
    for b in BOOKS:
        if b["book_id"] == book_id and b["grade"] in accessible_grades(grade) and track in b["tracks"]:
            return dict(b)
    return None


def get_any_course(book_id: str) -> dict | None:
    for b in BOOKS:
        if b["book_id"] == book_id:
            return dict(b)
    return None


def book_outline_text(book_id: str) -> str:
    """Compact chapter -> lessons outline, used only as a coverage hint.

    Delegates to the shared renderer so lesson `concepts` reach the model.
    """
    row = next((r for r in BOOKS if r["book_id"] == book_id), None)
    return _common.render_outline(row["outline"]) if row else ""


def get_catalog_stats() -> dict:
    return {"books": len(BOOKS)}
