"""Subject-independent helpers: multi-book scope, start message, reporting.

These work against any subject registry that satisfies the contract in
subjects/__init__.py, so the diagnostic engine stays single-implementation.
"""
from __future__ import annotations

from subjects.taxonomy import (
    GRADE_LABELS,
    GRADES,
    TRACKS,
    TRACK_LABELS,
    accessible_grades,
)

# The user asked for a hard cap: a diagnostic may cover at most three books.
MAX_BOOKS_PER_DIAGNOSTIC = 3

_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa_num(value) -> str:
    """Render a number with Persian digits, the way the rest of the UI does."""
    return str(value).translate(_FA_DIGITS)


def normalize_course_ids(raw) -> list[str]:
    """Accept a single id, a list, or a comma-separated string; de-duplicate."""
    if isinstance(raw, str):
        raw = [part for part in raw.replace("،", ",").split(",")]
    if not isinstance(raw, (list, tuple, set)):
        return []
    out: list[str] = []
    for item in raw:
        text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
    return out


def tracks_label(tracks, registry=None) -> str:
    """Persian wording for the set of tracks a textbook is shared by."""
    labels = getattr(registry, "TRACK_LABELS", None) or {}
    tracks = [str(t) for t in (tracks or []) if str(t) in labels]
    if not tracks:
        return ""
    if len(tracks) == 1:
        return labels[tracks[0]]
    if len(tracks) == len(labels):
        return "مشترک همهٔ رشته‌ها"
    return "مشترک " + " و ".join(labels[t] for t in tracks)


def public_course(course, registry=None) -> dict:
    """Normalise a registry book to the shape every consumer already expects.

    Registries follow the documented contract (``book_id`` / ``grade`` /
    ``tracks``), while the diagnostic engine, the opening message and the
    desktop UI were written against the older maths shape (``course_id`` /
    ``track`` / ``grade_label`` / ``track_label``).  Normalising in one place
    keeps both sides honest: a registry only ever declares the contract fields,
    and no consumer can raise ``KeyError`` on a book from a newer package.
    """
    if not course:
        return {}
    out = dict(course)
    book_id = str(out.get("book_id") or out.get("course_id") or "")
    grade = str(out.get("grade") or "")
    tracks = [str(t) for t in (out.get("tracks") or []) if t]
    grade_labels = getattr(registry, "GRADE_LABELS", None) or {}
    track_labels = getattr(registry, "TRACK_LABELS", None) or {}
    out["book_id"] = book_id
    out["course_id"] = str(out.get("course_id") or book_id)
    out["grade"] = grade
    out["grade_label"] = str(out.get("grade_label") or grade_labels.get(grade, ""))
    if not out.get("track"):
        # A book shared by several tracks has no single track of its own.
        out["track"] = tracks[0] if len(tracks) == 1 else ""
    out["track_label"] = str(
        out.get("track_label") or tracks_label(tracks, registry)
        or track_labels.get(out["track"], "")
    )
    return out


def registration_options() -> dict:
    """Grade/track choices offered at registration and in the in-app form.

    Derived from the canonical taxonomy, which is exactly the structure the
    book registries use. Every grade/track pair has at least one book
    somewhere in the catalog, so all three tracks are valid for all grades.
    """
    return {
        "grades": [{"value": g, "label": GRADE_LABELS[g]} for g in GRADES],
        "tracks": [{"value": t, "label": TRACK_LABELS[t]} for t in TRACKS],
    }


def resolve_courses(registry, course_ids, grade, track, *, is_admin=False,
                    max_books=MAX_BOOKS_PER_DIAGNOSTIC, catalog_label="این درس"):
    """Validate a (possibly multi-book) selection against one subject registry.

    Returns ``(courses, error)``; exactly one of the two is truthy.
    A student can only pick books inside the grade/track saved on their own
    account (cumulative: their grade and every lower grade of the same
    track); an admin may pick any book of that subject.
    """
    ids = normalize_course_ids(course_ids)
    if not ids:
        return [], "حداقل یک کتاب را برای آزمون انتخاب کن."
    if len(ids) > max_books:
        return [], f"حداکثر {fa_num(max_books)} کتاب را می‌توانی در یک آزمون انتخاب کنی."
    courses = []
    for cid in ids:
        if is_admin:
            course = registry.get_any_course(cid)
        else:
            course = registry.get_course(cid, grade, track)
        if not course:
            if is_admin:
                return [], f"کتاب انتخاب‌شده در فهرست {catalog_label} معتبر نیست."
            return [], "کتاب انتخاب‌شده جزو کتاب‌های مجاز پایه و رشتهٔ ثبت‌شدهٔ شما نیست."
        # Defence in depth: never trust a registry's eligibility on its own —
        # re-check the cumulative rule (same track, grade ≤ the user's own)
        # against the raw catalog before accepting the book.
        if not is_admin:
            raw = next((b for b in getattr(registry, "BOOKS", []) if b.get("book_id") == cid), None)
            if (not raw or raw.get("grade") not in accessible_grades(grade)
                    or track not in (raw.get("tracks") or [])):
                return [], "کتاب انتخاب‌شده جزو کتاب‌های مجاز پایه و رشتهٔ ثبت‌شدهٔ شما نیست."
        courses.append(public_course(course, registry))
    return courses, ""


def selected_books_label(courses: list[dict]) -> str:
    return "، ".join(course.get("title", "") for course in courses if course.get("title"))


def render_lesson(lesson) -> str:
    """Render a single lesson entry.

    A lesson is normally a plain title string.  Content-heavy subjects
    (تاریخ، فارسی، جغرافیا، جامعه‌شناسی، فلسفه و منطق) may instead use a dict
    ``{"title": ..., "concepts": [...]}`` so the model is told *what the lesson
    actually covers* instead of having to recall the textbook from memory.
    """
    if isinstance(lesson, dict):
        title = str(lesson.get("title", "")).strip()
        concepts = lesson.get("concepts")
        if concepts:
            if isinstance(concepts, (list, tuple, set)):
                concepts = "؛ ".join(str(c).strip() for c in concepts if str(c).strip())
            return f"{title} [مفاهیم کلیدی: {concepts}]"
        return title
    return str(lesson)


def render_outline(outline) -> str:
    """One line per chapter — the coverage hint handed to the model."""
    lines: list[str] = []
    for i, ch in enumerate(outline or [], 1):
        lessons = " / ".join(render_lesson(lesson) for lesson in ch.get("lessons", []))
        lines.append(f"{i}. {ch.get('chapter', '')}: {lessons}")
    return "\n".join(lines)


def combined_outline_text(registry, courses: list[dict]) -> str:
    """Chapter/lesson titles of every selected book, grouped per book."""
    blocks = []
    for course in courses:
        outline = registry.book_outline_text(course.get("book_id", ""))
        header = f"### {course.get('title', '')} — پایهٔ {course.get('grade_label', '')}"
        if course.get("book_code"):
            header += f" (کد {course['book_code']})"
        blocks.append(f"{header}\n{outline}")
    return "\n\n".join(blocks)


def build_start_message(registry, courses, excluded: str, *, max_books=MAX_BOOKS_PER_DIAGNOSTIC) -> str:
    """Opening user turn. Accepts one course dict or a list of them.

    The wording stays additive: with a single book it reads exactly like the
    original single-book build; with several it declares the whole set as scope.
    """
    items = courses if isinstance(courses, (list, tuple)) else [courses]
    items = [course for course in items if course]
    if not items:
        raise ValueError("کتابی برای شروع آزمون انتخاب نشده است.")
    first = items[0]
    outline = combined_outline_text(registry, items)
    if len(items) == 1:
        scope_line = f"کتاب انتخاب‌شده برای این آزمون: {first['title']}.\n"
        scope_rule = (
            "آزمون تشخیصی را با یک سؤال مستقل و کامل آغاز کن. سؤال آغازین باید یک مسئلهٔ منسجم و مرتبط با "
            "مهم‌ترین مباحث همین کتاب باشد و اگر طبیعی بود دو فصل مختلف را لمس کند."
        )
    else:
        titles = selected_books_label(items)
        scope_line = (
            f"کتاب‌های انتخاب‌شده برای این آزمون ({fa_num(len(items))} کتاب از حداکثر {fa_num(max_books)}): {titles}.\n"
        )
        scope_rule = (
            "آزمون تشخیصی را با یک سؤال مستقل و کامل آغاز کن. سؤال آغازین باید یک مسئلهٔ منسجم و مرتبط با "
            "مهم‌ترین مباحث مجموعهٔ همین کتاب‌های انتخاب‌شده باشد و اگر طبیعی بود دو فصل مختلف از دو کتاب "
            "مختلف را لمس کند. محدودهٔ مجاز تو فقط همین کتاب‌هاست؛ سراغ کتاب دیگری نرو."
        )
    return (
        f"دانش‌آموز: پایه {first.get('grade_label', '')}، رشته {first.get('track_label', '')}.\n"
        f"{scope_line}"
        f"فهرست فصل‌ها و درس‌های کتاب‌های انتخاب‌شده (برای پخش‌کردن سؤال‌ها روی کتاب‌ها؛ مفاهیم کلیدی هر درس داخل [] آمده است):\n{outline}\n"
        f"مباحثی که نخوانده: {excluded if excluded else 'هیچ'}.\n"
        f"{scope_rule} "
        "اگر به رابطه، معادله، جدول یا نمودار اشاره می‌کنی، خود آن را نیز در متن سؤال بیاور. "
        "سؤال نباید به چیزی خارج از متن ارجاع بدهد."
    )
