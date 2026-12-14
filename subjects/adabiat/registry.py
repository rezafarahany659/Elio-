"""Light-weight book registry for the humanities-literature assistant.

Same shape and same contract as the mathematics registry: which books exist,
who may open them, and a chapter/lesson outline (titles only) that helps the
model spread its questions over the whole book. No textbook text, no literary
device bank and no skill graph is stored: the diagnostic relies on the prompt
and the model's own knowledge of the Iranian curriculum.

Chapter/lesson titles were taken from the official textbook PDFs
(book codes 110203 / 111203 / 112203), not from a summary site.
"""
from __future__ import annotations

from subjects import common as _common

from subjects.taxonomy import TRACK_LABELS, GRADE_LABELS, accessible_grades

SHARED_LABEL = TRACK_LABELS['humanities']

BOOKS = [
    {
        'book_id': 'A01',
        'title': 'علوم و فنون ادبی (۱)',
        'grade': '10',
        'tracks': ['humanities'],
        'book_code': '110203',
        'outline': [
            {'chapter': 'فصل یکم',
             'lessons': ['مبانی تحلیل متن',
                         'سازه‌ها و عوامل تأثیرگذار در شعر فارسی',
                         'واج‌آرایی، واژه‌آرایی']},
            {'chapter': 'فصل دوم',
             'lessons': ['تاریخ ادبیات پیش از اسلام و قرن‌های اولیهٔ هجری',
                         'هماهنگی پاره‌های کلام',
                         'سجع و انواع آن']},
            {'chapter': 'فصل سوم',
             'lessons': ['سبک و سبک‌شناسی (سبک خراسانی)',
                         'وزن شعر فارسی',
                         'موازنه و ترصیع']},
            {'chapter': 'فصل چهارم',
             'lessons': ['زبان و ادبیات فارسی در سده‌های پنجم و ششم و ویژگی‌های سبکی آن',
                         'قافیه',
                         'جناس و انواع آن']},
        ],
    },
    {
        'book_id': 'A02',
        'title': 'علوم و فنون ادبی (۲)',
        'grade': '11',
        'tracks': ['humanities'],
        'book_code': '111203',
        'outline': [
            {'chapter': 'فصل یکم',
             'lessons': ['تاریخ ادبیات فارسی در قرن‌های هفتم، هشتم و نهم',
                         'پایه‌های آوایی',
                         'تشبیه']},
            {'chapter': 'فصل دوم',
             'lessons': ['سبک‌شناسی قرن‌های هفتم، هشتم و نهم (سبک عراقی)',
                         'پایه‌های آوایی همسان (۱)',
                         'مجاز']},
            {'chapter': 'فصل سوم',
             'lessons': ['تاریخ ادبیات فارسی در قرن‌های دهم و یازدهم',
                         'پایه‌های آوایی همسان (۲)',
                         'استعاره']},
            {'chapter': 'فصل چهارم',
             'lessons': ['سبک‌شناسی قرن‌های دهم و یازدهم (سبک هندی)',
                         'پایه‌های آوایی همسان دولختی',
                         'کنایه']},
        ],
    },
    {
        'book_id': 'A03',
        'title': 'علوم و فنون ادبی (۳)',
        'grade': '12',
        'tracks': ['humanities'],
        'book_code': '112203',
        'outline': [
            {'chapter': 'فصل یکم',
             'lessons': ['تاریخ ادبیات قرن‌های دوازدهم و سیزدهم (دورهٔ بازگشت و بیداری)',
                         'پایه‌های آوایی ناهمسان',
                         'مراعات نظیر، تلمیح و تضمین']},
            {'chapter': 'فصل دوم',
             'lessons': ['سبک‌شناسی قرن‌های دوازدهم و سیزدهم (دورهٔ بازگشت و بیداری)',
                         'اختیارات شاعری (۱): زبانی',
                         'لف و نشر، تضاد و متناقض‌نما']},
            {'chapter': 'فصل سوم',
             'lessons': ['تاریخ ادبیات قرن چهاردهم (دورهٔ معاصر و انقلاب اسلامی)',
                         'اختیارات شاعری (۲): وزنی',
                         'اغراق، ایهام و ایهام تناسب']},
            {'chapter': 'فصل چهارم',
             'lessons': ['سبک‌شناسی دورهٔ معاصر و انقلاب اسلامی',
                         'وزن در شعر نیمایی',
                         'حسن تعلیل، حس‌آمیزی و اسلوب معادله']},
        ],
    },
]


def _record(row: dict, track: str | None = None) -> dict:
    tracks = row['tracks']
    if track in TRACK_LABELS:
        key, label = track, TRACK_LABELS[track]
    elif len(tracks) > 1:
        key, label = 'shared', SHARED_LABEL
    else:
        key, label = tracks[0], TRACK_LABELS[tracks[0]]
    return {
        'course_id': row['book_id'],
        'book_id': row['book_id'],
        'title': row['title'],
        'grade': row['grade'],
        'grade_label': GRADE_LABELS[row['grade']],
        'track': key,
        'track_label': label,
        'book_code': row['book_code'],
    }


def eligible_books(grade: str, track: str) -> list[dict]:
    if grade not in GRADE_LABELS or track not in TRACK_LABELS:
        return []
    return [_record(r, track) for r in BOOKS if r['grade'] in accessible_grades(grade) and track in r['tracks']]


def all_books() -> list[dict]:
    rows = [_record(r) for r in BOOKS]
    return sorted(rows, key=lambda x: (int(x['grade']), x['book_code'], x['book_id']))


def get_course(book_id: str, grade: str, track: str) -> dict | None:
    return next((c for c in eligible_books(grade, track) if c['book_id'] == book_id), None)


def get_any_course(book_id: str) -> dict | None:
    return next((c for c in all_books() if c['book_id'] == book_id), None)


def book_outline_text(book_id: str) -> str:
    """Compact chapter -> lessons outline, used only as a coverage hint.

    Delegates to the shared renderer so lesson `concepts` reach the model.
    """
    row = next((r for r in BOOKS if r["book_id"] == book_id), None)
    return _common.render_outline(row["outline"]) if row else ""


def get_catalog_stats() -> dict:
    return {'books': len(BOOKS)}
