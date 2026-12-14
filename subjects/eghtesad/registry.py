"""Economics (اقتصاد) registry — 1 textbook, humanities track only.

  • E01 — اقتصاد (دهم): اصول انتخاب در کسب و کار، بازیگران اقتصاد،
    رشد و پیشرفت، اقتصاد در خانواده — 14 lessons / 4 فصل

The lesson titles are topic-level, but each lesson carries book-derived
`concepts` (extracted from the textbook's own headings) so the model can ask
a fair question straight from the book and understand the answer from it.
اقتصاد carries numbers, tables and simple calculations, so questions that
need a figure must bring the figure with them.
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
    # ── اقتصاد · پایهٔ دهم · انسانی و معارف ──────────────────────────
    {
        "book_id": "E01", "book_code": "110221",
        "title": "اقتصاد — انسانی",
        "grade": "10", "tracks": sorted(HUM_TRACKS),
        "outline": [
            {"chapter": "فصل اول: اصول انتخاب در کسب و کار", "lessons": [
                {"title": "درس ۱: کسب و کار و کارآفرینی", "concepts": [
                    "کسب‌وکار و کارآفرینی",
                    "نقش کارآفرینان",
                    "ویژگی‌های مشترک کارآفرینان موفق: تیزبینی، نوآوری، ریسک‌پذیری، خوش‌بینی، پرانگیزگی، یادگیرندگی"]},
                {"title": "درس ۲: انتخاب نوع کسب و کار", "concepts": [
                    "مزایا و معایب کسب‌وکار شخصی",
                    "ایجاد شرکت سهامی",
                    "ارکان شرکت: سهام‌داران، هیئت‌مدیره، مدیرعامل",
                    "معایب ایجاد شرکت سهامی"]},
                {"title": "درس ۳: اصول انتخاب درست", "concepts": [
                    "اقتصاد و مسئلهٔ انتخاب",
                    "خط بودجه",
                    "منفعت خالص",
                    "توجه به هزینه‌های هدررفته",
                    "چسبیدن به وضعیت فعلی"]},
                {"title": "درس ۴: مرز امکانات تولید", "concepts": [
                    "الگوهای اقتصادی",
                    "الگوی مرز امکانات تولید",
                    "منحنی مرز امکانات تولید",
                    "هزینهٔ فرصت",
                    "کارایی و ناکارایی"]},
            ]},
            {"chapter": "فصل دوم: بازیگران اصلی در میدان اقتصاد", "lessons": [
                {"title": "درس ۵: بازار چیست و چگونه عمل می‌کند؟", "concepts": [
                    "بنگاه و خانوار در اقتصاد",
                    "جریان چرخشی ساده",
                    "بازار محصولات و بازار عوامل تولید",
                    "تقاضا و عرضه",
                    "تعادل در بازار کالا و خدمات",
                    "انواع بازار، مازاد عرضه و مازاد تقاضا"]},
                {"title": "درس ۶: نقش دولت در اقتصاد چیست؟", "concepts": [
                    "وظایف دولت",
                    "انواع مالیات و اقسام مالیات بر درآمد",
                    "برخی مشکلات مالیات‌ستانی",
                    "بودجهٔ دولت"]},
                {"title": "درس ۷: تجارت بین‌الملل", "concepts": [
                    "تجارت بین‌الملل",
                    "مزیت نسبی و هزینهٔ فرصت",
                    "تجارت آزاد",
                    "سازمان‌ها و اتحادیه‌های اقتصادی منطقه‌ای",
                    "نگاهی به تحریم‌های اقتصادی"]},
            ]},
            {"chapter": "فصل سوم: اقتصاد رشد و پیشرفت", "lessons": [
                {"title": "درس ۸: رکود، بیکاری و فقر", "concepts": [
                    "رکود",
                    "بیکاری و اشتغال",
                    "جمعیت فعال، شاغل و بیکار؛ نرخ بیکاری",
                    "بازار نیروی کار و تعادل در آن",
                    "انواع بیکاری: اصطکاکی، فصلی، ساختاری، دوره‌ای",
                    "فقر، مسئولیت اجتماعی و الگوی جهادی فقرزدایی"]},
                {"title": "درس ۹: تورم و کاهش قدرت خرید", "concepts": [
                    "پول، ثروت و قدرت خرید",
                    "داستان پول و تاریخ پول",
                    "وظایف پول",
                    "نقدینگی",
                    "تورم، علل تورم و نقش دولت",
                    "پیامدهای تورم"]},
                {"title": "درس ۱۰: مقاوم‌سازی اقتصاد", "concepts": [
                    "اقتصاد و جهان پیچیده",
                    "مسیر تاریخی اقتصاد ایران",
                    "اقتصاد مقاومتی و استقلال اقتصادی"]},
                {"title": "درس ۱۱: رشد و پیشرفت اقتصادی", "concepts": [
                    "رشد اقتصادی",
                    "تولید ناخالص داخلی",
                    "شاخص دهک‌ها و وضعیت توزیع درآمد",
                    "شاخص توسعهٔ انسانی",
                    "عدالت، رشد و پیشرفت متوازن"]},
            ]},
            {"chapter": "فصل چهارم: اقتصاد در خانواده", "lessons": [
                {"title": "درس ۱۲: بودجه‌بندی", "concepts": [
                    "بودجه‌بندی",
                    "ثبت هزینه‌ها و درآمدها",
                    "بودجهٔ قابل پیش‌بینی",
                    "مراحل بودجه‌ریزی ماهیانه"]},
                {"title": "درس ۱۳: تصمیم‌گیری در مخارج", "concepts": [
                    "مهارت خرید و خرید هوشمندانه",
                    "مراحل تصمیم‌گیری: تعریف مسئله، تعیین معیارها، ارزیابی، تصمیم‌گیری",
                    "الگوی خرج کردن",
                    "مصرف مسئولانه"]},
                {"title": "درس ۱۴: پس‌انداز و سرمایه‌گذاری", "concepts": [
                    "پس‌انداز",
                    "سرمایه‌گذاری",
                    "بانک، سپرده و سود",
                    "خرید و فروش سهام",
                    "صندوق سرمایه‌گذاری"]},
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
