"""Persian Literature registry — 3 textbooks, all tracks, grades 10–12.

Persian (فارسی عمومی) is a shared textbook across all three نظری tracks.
Each book follows the same structure: 8 thematic chapters, each containing
2-3 lessons; every lesson ends with a کارگاه متن‌پژوهی (text-analysis
workshop) that exercises three domains:

  قلمرو زبانی   — vocabulary, spelling, grammar (دستور زبان)
  قلمرو ادبی    — literary devices, musicality, figurative language
  قلمرو فکری    — themes, meaning, worldview

Per the owner's rule, the کارگاه متن‌پژوهی is the ONLY question source for this
subject — so each lesson's `concepts` name the workshop's three domains, not the
companion texts (گنج حکمت / روان‌خوانی / شعرخوانی) that sit beside it and are
NOT examinable.
"""

from __future__ import annotations

from subjects import common as _common
from subjects.taxonomy import accessible_grades

GRADE_LABELS: dict[str, str] = {"10": "دهم", "11": "یازدهم", "12": "دوازدهم"}

TRACK_LABELS: dict[str, str] = {
    "experimental": "علوم تجربی",
    "math_physics": "ریاضی‌فیزیک",
    "humanities": "علوم انسانی",
}

# Whether a track is an official target of this subject.
# Persian is shared across all three نظری tracks.
TRACK_ACTIVE: set[str] = {"experimental", "math_physics", "humanities"}

# The workshop's three domains — the real question sources for every lesson.
_WORKSHOP: list[str] = [
    "کارگاه متن‌پژوهی — قلمرو زبانی (واژه، دستور، املا)",
    "کارگاه متن‌پژوهی — قلمرو ادبی (آرایه‌های ادبی، موسیقی شعر)",
    "کارگاه متن‌پژوهی — قلمرو فکری (معنا و مفهوم متن)",
]


def _l(title: str) -> dict:
    """A lesson whose questions come from its کارگاه متن‌پژوهی."""
    return {"title": title, "concepts": list(_WORKSHOP)}


BOOKS: list[dict] = [
    # ── Persian 10 ──────────────────────────────────────────────────
    {
        "book_id": "F01",
        "book_code": "110201",
        "title": "فارسی (۱)",
        "grade": "10",
        "tracks": sorted(TRACK_ACTIVE),
        "outline": [
            {
                "chapter": "فصل یکم: ادبیات تعلیمی",
                "lessons": [_l("درس ۱: چشمه"), _l("درس ۲: از آموختن، ننگ مدار")],
            },
            {
                "chapter": "فصل دوم: ادبیات پایداری",
                "lessons": [
                    _l("درس ۳: پاسداری از حقیقت"),
                    "درس ۴: درس آزاد (ادبیات بومی ۱)",
                    _l("درس ۵: بیداد ظالمان"),
                ],
            },
            {
                "chapter": "فصل سوم: ادبیات غنایی",
                "lessons": [_l("درس ۶: مهر و وفا"), _l("درس ۷: جمال و کمال")],
            },
            {
                "chapter": "فصل چهارم: ادبیات سفر و زندگی",
                "lessons": [_l("درس ۸: سفر به بصره"), _l("درس ۹: کلاس نقّاشی")],
            },
            {
                "chapter": "فصل پنجم: ادبیات انقلاب اسلامی",
                "lessons": [_l("درس ۱۰: دریادلان صف‌شکن"), _l("درس ۱۱: خاک آزادگان")],
            },
            {
                "chapter": "فصل ششم: ادبیات حماسی",
                "lessons": [_l("درس ۱۲: رستم و اشکبوس"), _l("درس ۱۳: گُردآفرید")],
            },
            {
                "chapter": "فصل هفتم: ادبیات داستانی",
                "lessons": [
                    _l("درس ۱۴: طوطی و بقّال"),
                    "درس ۱۵: درس آزاد (ادبیات بومی ۲)",
                    _l("درس ۱۶: خسرو"),
                ],
            },
            {
                "chapter": "فصل هشتم: ادبیات جهان",
                "lessons": [_l("درس ۱۷: سپیده دم"), _l("درس ۱۸: عظمتِ نگاه")],
            },
        ],
    },
    # ── Persian 11 ──────────────────────────────────────────────────
    {
        "book_id": "F02",
        "book_code": "111201",
        "title": "فارسی (۲)",
        "grade": "11",
        "tracks": sorted(TRACK_ACTIVE),
        "outline": [
            {
                "chapter": "فصل یکم: ادبیات تعلیمی",
                "lessons": [_l("درس ۱: همّت"), _l("درس ۲: قاضی بُست")],
            },
            {
                "chapter": "فصل دوم: ادبیات پایداری",
                "lessons": [
                    _l("درس ۳: در امواج سند"),
                    "درس ۴: درس آزاد (ادبیات بومی ۱)",
                    _l("درس ۵: آغازگری تنها"),
                ],
            },
            {
                "chapter": "فصل سوم: ادبیات غنایی",
                "lessons": [_l("درس ۶: پروردهٔ عشق"), _l("درس ۷: باران محبّت")],
            },
            {
                "chapter": "فصل چهارم: ادبیات سفر و زندگی",
                "lessons": [_l("درس ۸: در کوی عاشقان"), _l("درس ۹: ذوق لطیف")],
            },
            {
                "chapter": "فصل پنجم: ادبیات انقلاب اسلامی",
                "lessons": [_l("درس ۱۰: بانگ جَرَس"), _l("درس ۱۱: یاران عاشق")],
            },
            {
                "chapter": "فصل ششم: ادبیات حماسی",
                "lessons": [
                    _l("درس ۱۲: کاوهٔ دادخواه"),
                    "درس ۱۳: درس آزاد (ادبیات بومی ۲)",
                    _l("درس ۱۴: حملۀ حیدری"),
                ],
            },
            {
                "chapter": "فصل هفتم: ادبیات داستانی",
                "lessons": [_l("درس ۱۵: کبوتر طوق‌دار"), _l("درس ۱۶: قصّۀ عینکم")],
            },
            {
                "chapter": "فصل هشتم: ادبیات جهان",
                "lessons": [_l("درس ۱۷: خاموشی دریا"), _l("درس ۱۸: خوان عدل")],
            },
        ],
    },
    # ── Persian 12 ──────────────────────────────────────────────────
    {
        "book_id": "F03",
        "book_code": "112201",
        "title": "فارسی (۳)",
        "grade": "12",
        "tracks": sorted(TRACK_ACTIVE),
        "outline": [
            {
                "chapter": "فصل یکم: ادبیات تعلیمی",
                "lessons": [_l("درس ۱: شکر نعمت"), _l("درس ۲: مست و هُشیار")],
            },
            {
                "chapter": "فصل دوم: ادبیات پایداری",
                "lessons": [
                    _l("درس ۳: آزادی"),
                    "درس ۴: درس آزاد (ادبیات بومی ۱)",
                    _l("درس ۵: دماوندیه"),
                ],
            },
            {
                "chapter": "فصل سوم: ادبیات غنایی",
                "lessons": [_l("درس ۶: نی‌نامه"), _l("درس ۷: در حقیقت عشق")],
            },
            {
                "chapter": "فصل چهارم: ادبیات سفر و زندگی",
                "lessons": [_l("درس ۸: از پاریز تا پاریس"), _l("درس ۹: کویر")],
            },
            {
                "chapter": "فصل پنجم: ادبیات انقلاب اسلامی",
                "lessons": [_l("درس ۱۰: فصل شکوفایی"), _l("درس ۱۱: آن شب عزیز")],
            },
            {
                "chapter": "فصل ششم: ادبیات حماسی",
                "lessons": [_l("درس ۱۲: گذر سیاوش از آتش"), _l("درس ۱۳: خوانِ هشتم")],
            },
            {
                "chapter": "فصل هفتم: ادبیات داستانی",
                "lessons": [
                    _l("درس ۱۴: سی مرغ و سیمرغ"),
                    "درس ۱۵: درس آزاد (ادبیات بومی ۲)",
                    _l("درس ۱۶: کباب غاز"),
                ],
            },
            {
                "chapter": "فصل هشتم: ادبیات جهان",
                "lessons": [_l("درس ۱۷: مسافر"), _l("درس ۱۸: سفر به اعماق")],
            },
        ],
    },
]


def eligible_books(grade: str, track: str) -> list[dict]:
    """Books this student may select, given grade and track."""
    return [
        book
        for book in BOOKS
        if book["grade"] in accessible_grades(grade) and track in book["tracks"]
    ]


def all_books() -> list[dict]:
    """Every book the subject owns, regardless of grade/track."""
    return list(BOOKS)


def get_course(book_id: str, grade: str, track: str) -> dict | None:
    """A single book the student is authorised to open (path-enforced)."""
    for book in BOOKS:
        if book["book_id"] == book_id and book["grade"] in accessible_grades(grade) and track in book["tracks"]:
            return dict(book)
    return None


def get_any_course(book_id: str) -> dict | None:
    """Look up a book by id, ignoring grade/track (used by admin & reporting)."""
    for book in BOOKS:
        if book["book_id"] == book_id:
            return dict(book)
    return None


def book_outline_text(book_id: str) -> str:
    """Compact chapter -> lessons outline, used only as a coverage hint.

    Delegates to the shared renderer so lesson `concepts` reach the model.
    """
    row = next((r for r in BOOKS if r["book_id"] == book_id), None)
    return _common.render_outline(row["outline"]) if row else ""


def get_catalog_stats() -> dict:
    return {"books": len(BOOKS)}
