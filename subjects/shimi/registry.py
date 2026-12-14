"""Chemistry (شیمی) registry — 3 textbooks, shared by both science tracks.

  • C01 — شیمی (۱) دهم: کیهان/گازها/آب — 3 فصل
  • C02 — شیمی (۲) یازدهم: جدول تناوبی، گرماشیمی، پوشاک — 3 فصل
  • C03 — شیمی (۳) دوازدهم: تندرستی، الکتروشیمی، مواد، آینده — 4 فصل

Unlike فیزیک, شیمی has ONE book per grade shared by ریاضی‌فیزیک and علوم
تجربی — the official book code is the same (110210 / 111210 / 112210).

شیمی mixes symbolic reasoning (آرایش الکترونی، معادله، استوکیومتری) with
laboratory and everyday context, so a fair question must carry any equation,
table or data it refers to.
"""

from __future__ import annotations

from subjects import common as _common
from subjects.taxonomy import accessible_grades

GRADE_LABELS = {"10": "دهم", "11": "یازدهم", "12": "دوازدهم"}
TRACK_LABELS = {
    "experimental": "علوم تجربی", "math_physics": "ریاضی‌فیزیک", "humanities": "علوم انسانی",
}
SCIENCE_TRACKS = {"experimental", "math_physics"}

BOOKS: list[dict] = [
    # ── شیمی (۱) · پایهٔ دهم · ریاضی و تجربی ──────────────────────────
    {
        "book_id": "C01", "book_code": "110210",
        "title": "شیمی (۱) — ریاضی و تجربی",
        "grade": "10", "tracks": sorted(SCIENCE_TRACKS),
        "outline": [
            {"chapter": "فصل اول: کیهان، زادگاه عنصرها", "lessons": [
                "اتم، ایزوتوپ و جرم اتمی میانگین",
                "آرایش الکترونی",
                "مول و محاسبات آن",
            ]},
            {"chapter": "فصل دوم: ردّ پای گازها در زندگی", "lessons": [
                "ساختار لوویس",
                "سوختن و استوکیومتری گازها",
            ]},
            {"chapter": "فصل سوم: آب، آهنگ زندگی", "lessons": [
                "آب و ویژگی‌های آن",
                "انحلال‌پذیری",
                "غلظت محلول",
            ]},
        ],
    },
    # ── شیمی (۲) · پایهٔ یازدهم · ریاضی و تجربی ───────────────────────
    {
        "book_id": "C02", "book_code": "111210",
        "title": "شیمی (۲) — ریاضی و تجربی",
        "grade": "11", "tracks": sorted(SCIENCE_TRACKS),
        "outline": [
            {"chapter": "فصل اول: قدر هدایای زمینی را بدانیم", "lessons": [
                "جدول تناوبی و روندهای تناوبی",
                "استوکیومتری، بازده و درصد خلوص",
                "هیدروکربن‌ها و شیمی آلی",
            ]},
            {"chapter": "فصل دوم: در پی غذای سالم", "lessons": [
                "گرماسنجی و گرمای ویژه",
                "آنتالپی و قانون هس",
                "سرعت واکنش و عوامل مؤثر بر آن",
            ]},
            {"chapter": "فصل سوم: پوشاک، نیازی پایان‌ناپذیر", "lessons": [
                "گروه‌های عاملی",
                "الکل‌ها و اسیدهای آلی، واکنش استری شدن",
                "پلیمر و واکنش بسپارش",
            ]},
        ],
    },
    # ── شیمی (۳) · پایهٔ دوازدهم · ریاضی و تجربی ──────────────────────
    {
        "book_id": "C03", "book_code": "112210",
        "title": "شیمی (۳) — ریاضی و تجربی",
        "grade": "12", "tracks": sorted(SCIENCE_TRACKS),
        "outline": [
            {"chapter": "فصل اول: مولکول‌ها در خدمت تندرستی", "lessons": [
                "زندگی با شوینده‌ها، آلاینده‌ها و پاک‌کننده‌ها",
                "پاک‌کننده‌های غیرصابونی و خورنده",
                "اسیدها و بازها، رسانایی الکتریکی و درجهٔ یونش",
                "سامانه‌های تعادلی و pH محلول‌ها",
                "واکنش شوینده‌های خورنده",
            ]},
            {"chapter": "فصل دوم: آسایش و رفاه در سایهٔ شیمی", "lessons": [
                "الکتروشیمی و واکنش‌های اکسایش ـ کاهش",
                "تبدیل انرژی شیمیایی به الکتریکی",
                "تولید انرژی سبز با سلول سوختی و برق‌کافت",
                "خوردگی و رقابت برای اکسایش",
            ]},
            {"chapter": "فصل سوم: شیمی، جلوه‌ای از هنر، زیبایی و ماندگاری", "lessons": [
                "سیلیس، گرافن و سازه‌های یخی",
                "رفتار مولکول‌ها، توزیع الکترون‌ها و شاره‌های مولکولی و یونی",
                "چینش یون‌ها در جامد یونی",
                "فلزها، عنصرهایی شکل‌پذیر با جلایی زیبا",
            ]},
            {"chapter": "فصل چهارم: شیمی، راهی به سوی آینده‌ای روشن‌تر", "lessons": [
                "کاهش آلودگی هوا و انرژی فعال‌سازی واکنش‌ها",
                "آمونیاک، بهره‌وری در کشاورزی و تعادل‌های گازی",
                "ارزش فناوری‌های شیمیایی و سنتز مولکول‌های آلی",
                "بطری PET و بازیافت آن",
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
