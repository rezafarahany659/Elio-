"""Subject (درس) packages for SDDesk.

Each subject folder exposes two modules with a fixed contract:

  registry.py -> TRACK_LABELS, GRADE_LABELS, BOOKS, eligible_books, all_books,
                 get_course, get_any_course, book_outline_text, get_catalog_stats
  prompts.py  -> SYSTEM_PROMPT

Adding a new subject is therefore: drop a folder here, add one entry to
SUBJECTS, and register it in the desktop menu. Nothing in the diagnostic engine
itself needs to change.

Nothing here imports a subject module at import time: loading is lazy so that a
broken subject package cannot stop the application from starting.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass, field

from subjects import common

# Menu order is the order of this list.
SUBJECTS = [
    {
        "subject_id": "math",
        "label": "دستیار ریاضی",
        "icon": "∑",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های ریاضی دورهٔ متوسطهٔ دوم",
        "scope_hint": "فقط کتاب‌های مجاز همین پایه و رشته نمایش داده می‌شوند.",
        "report_label": "درس ریاضی",
        "catalog_label": "کتاب‌های ریاضی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "مراحل فکرت را بنویس؛ اگر لازم است شکل یا محاسبه را توضیح بده.",
    },
    {
        "subject_id": "adabiat",
        "label": "دستیار ادبیات علوم انسانی",
        "icon": "✒",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های علوم و فنون ادبی رشتهٔ علوم انسانی",
        "scope_hint": "کتاب‌های علوم و فنون ادبی پایه‌های دهم تا دوازدهم رشتهٔ علوم انسانی.",
        "report_label": "علوم و فنون ادبی",
        "catalog_label": "کتاب‌های علوم و فنون ادبی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و تحلیل یا دلیل خودت را هم توضیح بده؛ اگر نام اصطلاح فنی را نمی‌دانی، با زبان خودت توضیح بده.",
    },
    {
        "subject_id": "farsi",
        "label": "دستیار فارسی عمومی",
        "icon": "📖",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های فارسی عمومی — مشترک هر سه رشتهٔ نظری",
        "scope_hint": "کتاب‌های فارسی عمومی پایه‌های دهم تا دوازدهم — مشترک بین ریاضی، تجربی و انسانی.",
        "report_label": "فارسی عمومی",
        "catalog_label": "کتاب‌های فارسی عمومی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و دلیلت را توضیح بده؛ اگر از اصطلاح فنی مطمئن نیستی، با زبان خودت توضیح بده.",
    },
    {
        "subject_id": "english",
        "label": "دستیار زبان انگلیسی",
        "icon": "🔤",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های Vision — زبان انگلیسی مشترک هر سه رشته",
        "scope_hint": "کتاب‌های Vision 1/2/3 پایه‌های دهم تا دوازدهم — مشترک بین ریاضی، تجربی و انسانی.",
        "report_label": "زبان انگلیسی",
        "catalog_label": "کتاب‌های Vision",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را به انگلیسی یا فارسی بنویس — هرطور که ازت خواسته شد.",
    },
    {
        "subject_id": "dini",
        "label": "دستیار دین و زندگی",
        "icon": "☪",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های دین و زندگی — عمومی و انسانی",
        "scope_hint": "نسخهٔ عمومی (ریاضی/تجربی) و انسانی — ۶ کتاب در پایه‌های دهم تا دوازدهم.",
        "report_label": "دین و زندگی",
        "catalog_label": "کتاب‌های دین و زندگی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و دلیلت را توضیح بده؛ اگر از اصطلاح فنی مطمئن نیستی، با زبان خودت توضیح بده.",
    },
    {
        "subject_id": "arabic",
        "label": "دستیار عربی",
        "icon": "ع",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های عربی — عمومی و انسانی",
        "scope_hint": "نسخهٔ عمومی (ریاضی/تجربی) و انسانی — ۶ کتاب در پایه‌های دهم تا دوازدهم.",
        "report_label": "عربی",
        "catalog_label": "کتاب‌های عربی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و دلیلت را توضیح بده. برای ترجمه، جمله را کامل بنویس.",
    },
    {
        "subject_id": "tarikh",
        "label": "دستیار تاریخ",
        "icon": "🏛",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های تاریخ — عمومی و انسانی",
        "scope_hint": "تاریخ معاصر ایران (عمومی) و تاریخ ۱ تا ۳ (انسانی) در پایه‌های دهم تا دوازدهم.",
        "report_label": "تاریخ",
        "catalog_label": "کتاب‌های تاریخ",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و علت یا دلیلش را توضیح بده.",
    },
    {
        "subject_id": "joghrafia",
        "label": "دستیار جغرافیا",
        "icon": "🗺",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های جغرافیا — مشترک و انسانی",
        "scope_hint": "جغرافیای ایران (دهم، همهٔ رشته‌ها) و جغرافیا ۲ و ۳ (انسانی).",
        "report_label": "جغرافیا",
        "catalog_label": "کتاب‌های جغرافیا",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و علت یا دلیلش را توضیح بده.",
    },
    {
        "subject_id": "jameeshenasi",
        "label": "دستیار جامعه‌شناسی",
        "icon": "👥",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های جامعه‌شناسی — انسانی",
        "scope_hint": "جامعه‌شناسی ۱ تا ۳ (انسانی) در پایه‌های دهم تا دوازدهم.",
        "report_label": "جامعه‌شناسی",
        "catalog_label": "کتاب‌های جامعه‌شناسی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و دلیل یا مثالش را توضیح بده.",
    },
    {
        "subject_id": "falsafeh",
        "label": "دستیار فلسفه و منطق",
        "icon": "🤔",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های فلسفه و منطق — انسانی",
        "scope_hint": "منطق (دهم)، فلسفه ۱ (یازدهم) و فلسفه ۲ (دوازدهم) — انسانی و معارف.",
        "report_label": "فلسفه و منطق",
        "catalog_label": "کتاب‌های فلسفه و منطق",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و استدلال یا دلیلش را توضیح بده.",
    },
    {
        "subject_id": "eghtesad",
        "label": "دستیار اقتصاد",
        "icon": "💰",
        "description": "عیب‌یابی ریشه‌ای کتاب اقتصاد — انسانی",
        "scope_hint": "اقتصاد پایهٔ دهم (انسانی و معارف).",
        "report_label": "اقتصاد",
        "catalog_label": "کتاب اقتصاد",
        "grade_scope": "grade_10",
        "answer_format_hint": "پاسخت را بنویس و دلیل یا محاسبه‌اش را توضیح بده.",
    },
    {
        "subject_id": "ravanshenasi",
        "label": "دستیار روان‌شناسی",
        "icon": "🧠",
        "description": "عیب‌یابی ریشه‌ای کتاب روان‌شناسی — انسانی",
        "scope_hint": "روان‌شناسی پایهٔ یازدهم (انسانی و معارف).",
        "report_label": "روان‌شناسی",
        "catalog_label": "کتاب روان‌شناسی",
        "grade_scope": "grade_11",
        "answer_format_hint": "پاسخت را بنویس و توضیح بده چرا.",
    },
    {
        "subject_id": "fizik",
        "label": "دستیار فیزیک",
        "icon": "⚛",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های فیزیک — ریاضی‌فیزیک و تجربی",
        "scope_hint": "فیزیک ۱ تا ۳، در دو نسخهٔ جدا برای ریاضی‌فیزیک و علوم تجربی.",
        "report_label": "فیزیک",
        "catalog_label": "کتاب‌های فیزیک",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را مرحله‌به‌مرحله بنویس و رابطه‌ها را ذکر کن.",
    },
    {
        "subject_id": "zist",
        "label": "دستیار زیست‌شناسی",
        "icon": "🧬",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های زیست‌شناسی — علوم تجربی",
        "scope_hint": "زیست‌شناسی ۱ تا ۳ (علوم تجربی) در پایه‌های دهم تا دوازدهم.",
        "report_label": "زیست‌شناسی",
        "catalog_label": "کتاب‌های زیست‌شناسی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را بنویس و سازوکار یا دلیلش را توضیح بده.",
    },
    {
        "subject_id": "shimi",
        "label": "دستیار شیمی",
        "icon": "⚗",
        "description": "عیب‌یابی ریشه‌ای کتاب‌های شیمی — ریاضی‌فیزیک و تجربی",
        "scope_hint": "شیمی ۱ تا ۳، کتاب مشترک ریاضی‌فیزیک و علوم تجربی.",
        "report_label": "شیمی",
        "catalog_label": "کتاب‌های شیمی",
        "grade_scope": "grades_10_12",
        "answer_format_hint": "پاسخت را مرحله‌به‌مرحله بنویس و رابطه یا معادله‌اش را ذکر کن.",
    },
]

SUBJECT_IDS = tuple(item["subject_id"] for item in SUBJECTS)
DEFAULT_SUBJECT = "math"


def list_subjects() -> list[dict]:
    return [dict(item) for item in SUBJECTS]


def get_subject_meta(subject_id: str) -> dict | None:
    for item in SUBJECTS:
        if item["subject_id"] == subject_id:
            return dict(item)
    return None


def normalize_subject_id(value) -> str:
    """Unknown or missing subject ids fall back to the default subject."""
    text = str(value or "").strip().lower()
    return text if text in SUBJECT_IDS else DEFAULT_SUBJECT


@dataclass
class LoadedSubject:
    subject_id: str
    meta: dict
    registry: object
    system_prompt: str
    extra: dict = field(default_factory=dict)

    @property
    def label(self) -> str:
        return self.meta.get("label", self.subject_id)

    @property
    def icon(self) -> str:
        return self.meta.get("icon", "•")

    @property
    def report_label(self) -> str:
        return self.meta.get("report_label", self.label)

    @property
    def catalog_label(self) -> str:
        return self.meta.get("catalog_label", "این درس")


_CACHE: dict[str, LoadedSubject] = {}


def load_subject(subject_id) -> LoadedSubject:
    sid = normalize_subject_id(subject_id)
    if sid in _CACHE:
        return _CACHE[sid]
    meta = get_subject_meta(sid)
    if not meta:
        raise KeyError(f"درس ناشناخته: {subject_id}")
    registry = importlib.import_module(f"subjects.{sid}.registry")
    prompts = importlib.import_module(f"subjects.{sid}.prompts")
    loaded = LoadedSubject(
        subject_id=sid,
        meta=meta,
        registry=registry,
        system_prompt=str(getattr(prompts, "SYSTEM_PROMPT", "")),
    )
    _CACHE[sid] = loaded
    return loaded


def contract_errors(subject_id) -> list[str]:
    """Read-only contract check, used by the test-suite and by /api/subjects."""
    problems: list[str] = []
    try:
        subject = load_subject(subject_id)
    except Exception as exc:  # pragma: no cover - surfaced as a message
        return [f"بارگذاری ناموفق: {exc}"]
    required = (
        "TRACK_LABELS", "GRADE_LABELS", "BOOKS", "eligible_books", "all_books",
        "get_course", "get_any_course", "book_outline_text", "get_catalog_stats",
    )
    for name in required:
        if not hasattr(subject.registry, name):
            problems.append(f"registry.{name} موجود نیست")
    if not subject.system_prompt.strip():
        problems.append("SYSTEM_PROMPT خالی است")
    for course in getattr(subject.registry, "BOOKS", []):
        if not course.get("book_code"):
            problems.append(f"{course.get('book_id')}: کد کتاب خالی است")
        if len(course.get("outline") or []) < 1:
            problems.append(f"{course.get('book_id')}: فهرست فصل‌ها خالی است")
        # Registries only declare the contract fields; the engine and the UI read
        # the normalised view.  Check it here so a package that would KeyError
        # at question time fails loudly in the suite instead.
        try:
            view = common.public_course(course, subject.registry)
        except Exception as exc:  # pragma: no cover - surfaced as a message
            problems.append(f"{course.get('book_id')}: نرمال‌سازی ناموفق ({exc})")
            continue
        for key in ("book_id", "course_id", "grade", "grade_label", "track_label"):
            if not view.get(key):
                problems.append(f"{course.get('book_id')}: فیلد «{key}» پس از نرمال‌سازی خالی است")
    return problems


def subject_for_course(book_id):
    """The subject package that owns a book id, or None.

    Callers that only hold a course dict use this instead of assuming maths, so
    adding a subject never silently falls back to the wrong registry.
    """
    if not book_id:
        return None
    for subject_id in SUBJECT_IDS:
        try:
            subject = load_subject(subject_id)
        except Exception:
            continue
        if subject.registry.get_any_course(book_id):
            return subject
    return None
