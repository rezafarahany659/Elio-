"""Psychology (روان‌شناسی) registry — 1 textbook, humanities track only.

  • R01 — روان‌شناسی (یازدهم): روان‌شناسی، رشد، احساس/توجه/ادراک، حافظه،
    تفکر (حل مسئله، تصمیم‌گیری)، انگیزه و نگرش، سلامت — 8 lessons

The official فهرست lists the eight lessons flat (no chapters), so they are
grouped under a single heading rather than inventing a chapter split the
book does not have.  Each lesson carries book-derived `concepts` extracted
from the textbook's own headings.
"""

from __future__ import annotations

from subjects import common as _common
from subjects.taxonomy import accessible_grades

GRADE_LABELS = {"10": "دهم", "11": "یازدهم", "12": "دوازدهم"}
TRACK_LABELS = {
    "experimental": "علوم تجربی", "math_physics": "ریاضی‌فیزیک", "humanities": "علوم انسانی",
}
HUM_TRACKS = {"humanities"}

BOOKS: list[dict] = [
    # ── روان‌شناسی · پایهٔ یازدهم · انسانی و معارف ─────────────────────
    {
        "book_id": "R01", "book_code": "111224",
        "title": "روان‌شناسی — انسانی",
        "grade": "11", "tracks": sorted(HUM_TRACKS),
        "outline": [
            {"chapter": "درس‌ها", "lessons": [
                {"title": "درس ۱: روان‌شناسی (تعریف و روش مورد مطالعه)", "concepts": [
                    "روان‌شناسی و تعریف آن",
                    "علم تجربی و روش‌های کسب آگاهی و معرفت",
                    "مراحل روش علمی: مسئله، فرضیه، نظریه",
                    "هدف‌های علم روان‌شناسی: توصیف، تبیین، پیش‌بینی، کنترل",
                    "شناخت پایه و شناخت عالی (استدلال، قضاوت، حل مسئله، تصمیم‌گیری، توجه، ادراک، حافظه، تفکر)",
                    "بخش‌های مغز و دو نیمکرهٔ آن"]},
                {"title": "درس ۲: روان‌شناسی رشد", "concepts": [
                    "تعریف روان‌شناسی رشد و تغییرات رشدی",
                    "عوامل وراثتی و عوامل محیطی",
                    "دوره‌های زندگی: قبل از تولد، کودکی، نوجوانی، بزرگسالی",
                    "رشد هیجانی، اجتماعی و شناختی در دورهٔ کودکی و نوجوانی",
                    "هویت‌یابی و چهار مسئلهٔ آن: انسانی، جنسیت، فردیت، پایداری"]},
                {"title": "درس ۳: احساس، توجه، ادراک", "concepts": [
                    "احساس و آستانهٔ حس",
                    "حواس مختلف (بینایی، شنوایی، چشایی، بویایی، لامسه)",
                    "توجه و تمرکز",
                    "عوامل ایجاد تمرکز و موانع تمرکز",
                    "کارکردهای توجه و ساماندهی توجه",
                    "ادراک، توهم و گشتالت",
                    "تأثیر زمینه بر ادراک"]},
                {"title": "درس ۴: حافظه و علل فراموشی", "concepts": [
                    "حافظه و مراحل سه‌گانهٔ آن",
                    "انواع حافظه",
                    "علل فراموشی",
                    "عوامل مؤثر بر فراموشی"]},
                {"title": "درس ۵: تفکر (۱): حل مسئله", "concepts": [
                    "تفکر",
                    "حل مسئله و مراحل آن",
                    "موانع و خطاهای حل مسئله"]},
                {"title": "درس ۶: تفکر (۲): تصمیم‌گیری", "concepts": [
                    "تصمیم‌گیری",
                    "مراحل تصمیم‌گیری",
                    "خطاهای تصمیم‌گیری"]},
                {"title": "درس ۷: انگیزه و نگرش", "concepts": [
                    "انگیزه و انواع آن",
                    "نگرش و اجزای آن",
                    "تغییر نگرش"]},
                {"title": "درس ۸: روان‌شناسی سلامت", "concepts": [
                    "سلامت و بیماری",
                    "روان‌شناسی سلامت",
                    "فشار روانی (استرس)",
                    "راهبردهای مقابله"]},
            ]},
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
