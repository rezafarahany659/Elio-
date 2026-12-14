"""Philosophy & Logic (فلسفه و منطق) registry — 3 textbooks, humanities track only.

  • P01 — منطق (دهم): منطق، ترازوی اندیشه ← قضیه و قیاس ← منطق کاربردی — 10 lessons
  • P02 — فلسفه (۱) (یازدهم): فلسفه و ابعاد آن، معرفت و شناخت، انسان — 11 lessons
  • P03 — فلسفه (۲) (دوازدهم): هستی، خدا و عقل، سیر فلسفه در جهان اسلام — 12 lessons

منطق is skill-like: the form of the reasoning is the subject, but each
lesson still carries book-derived `concepts` (its own headings) so the model
can ask a fair, book-grounded question.  فلسفه is content-grounded: each
lesson's concepts come from the textbook's own headings.

The official preface of فلسفه (۲) states two exam rules the prompt carries:
divergent activities (those marked with *) must NOT be a source of exam
questions, and margin notes (حاشیه) are forbidden for final and national
exams.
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
    # ── منطق · پایهٔ دهم · انسانی و معارف ────────────────────────────
    {
        "book_id": "P01", "book_code": "110223",
        "title": "منطق — انسانی",
        "grade": "10", "tracks": sorted(HUM_TRACKS),
        "outline": [
            {"chapter": "بخش نخست: منطق، ترازوی اندیشه", "lessons": [
                {"title": "درس ۱: منطق، ترازوی اندیشه", "concepts": [
                    "منطق، ترازوی اندیشه",
                    "حیطۀ کاربرد منطق",
                    "تصور و تصدیق",
                    "تعریف و استدلال"]},
            ]},
            {"chapter": "بخش دوم: روابط میان ذهن، زبان و خارج", "lessons": [
                {"title": "درس ۲: لفظ و معنا", "concepts": [
                    "لفظ و معنا",
                    "اشتراک لفظ",
                    "ابهام در مرجع ضمیر",
                    "مغالطات ناشی از الفاظ"]},
                {"title": "درس ۳: مفهوم و مصداق", "concepts": [
                    "مفهوم و مصداق",
                    "مفهوم جزئی و مفهوم کلی",
                    "نسبت‌های چهارگانه: تساوی، تباین، عموم و خصوص مطلق، عموم و خصوص من وجه"]},
            ]},
            {"chapter": "بخش سوم: تعریف", "lessons": [
                {"title": "درس ۴: انواع و شرایط تعریف", "concepts": [
                    "اقسام تعریف",
                    "تعریف لفظی و تعریف از طریق ذکر مصادیق",
                    "تعریف لغوی",
                    "شرایط تعریف صحیح"]},
            ]},
            {"chapter": "بخش چهارم: استدلال استقرایی", "lessons": [
                {"title": "درس ۵: اقسام استدلال استقرایی", "concepts": [
                    "اقسام استدلال",
                    "استقرا و استقرای تام",
                    "تمثیل",
                    "استنتاج بهترین تبیین",
                    "استقرا و علوم تجربی"]},
            ]},
            {"chapter": "بخش پنجم: قضیهٔ حملی و قیاس اقترانی", "lessons": [
                {"title": "درس ۶: قضیهٔ حملی", "concepts": [
                    "قضیه و اقسام آن",
                    "قضیۀ حملی",
                    "اجزای قضیۀ محصوره و سور قضیه",
                    "موجبه و سالبه، کلیه و جزئیه",
                    "قضیۀ شخصیه"]},
                {"title": "درس ۷: احکام قضایا", "concepts": [
                    "مربع تقابل",
                    "صدق و کذب قضایا",
                    "تناقض و تضاد"]},
                {"title": "درس ۸: قیاس اقترانی", "concepts": [
                    "قیاس اقترانی",
                    "شکل‌های قیاس اقترانی"]},
            ]},
            {"chapter": "بخش ششم: قضیهٔ شرطی و قیاس استثنایی", "lessons": [
                {"title": "درس ۹: قضیهٔ شرطی و قیاس استثنایی", "concepts": [
                    "قضیۀ شرطی و اقسام آن",
                    "قیاس استثنایی"]},
            ]},
            {"chapter": "بخش هفتم: منطق کاربردی", "lessons": [
                {"title": "درس ۱۰: سنجش‌گری در تفکر", "concepts": [
                    "مغالطات",
                    "سنجش‌گری در تفکر"]},
            ]},
        ],
    },
    # ── فلسفه (۱) · پایهٔ یازدهم · انسانی و معارف ────────────────────
    {
        "book_id": "P02", "book_code": "111226",
        "title": "فلسفه (۱) — انسانی",
        "grade": "11", "tracks": sorted(HUM_TRACKS),
        "outline": [
            {"chapter": "فصل اول: فلسفه و ابعاد آن", "lessons": [
                {"title": "درس ۱: چیستی فلسفه", "concepts": [
                    "انسان و تفکر", "مراحل تفکر",
                    "مسئله‌های فلسفی", "دانش فلسفه و معنای آن",
                    "ویژگی‌های فلسفه"]},
                {"title": "درس ۲: ریشه و شاخه‌های فلسفه", "concepts": [
                    "ریشهٔ فلسفه",
                    "شاخه‌های فلسفه: وجودشناسی، معرفت‌شناسی، اخلاق",
                    "فلسفه‌های مضاف و علوم"]},
                {"title": "درس ۳: فلسفه و زندگی", "concepts": [
                    "معنای زندگی",
                    "فواید تفکر فلسفی"]},
                {"title": "درس ۴: آغاز تاریخی فلسفه", "concepts": [
                    "آغاز تاریخی فلسفه",
                    "فلسفه در یونان",
                    "تالس و فیلسوفان نخستین",
                    "سوفیست‌ها",
                    "سقراط"]},
                {"title": "درس ۵: زندگی بر اساس اندیشه", "concepts": [
                    "زندگی بر اساس اندیشه",
                    "ارائۀ استدلال صحیح و معیار پذیرش پاسخ"]},
            ]},
            {"chapter": "فصل دوم: معرفت و شناخت", "lessons": [
                {"title": "درس ۶: امکان شناخت", "concepts": [
                    "چیستی معرفت",
                    "امکان معرفت",
                    "ناسازگاری شک مطلق",
                    "پیشرفت پیوستۀ دانش انسان"]},
                {"title": "درس ۷: ابزارهای شناخت", "concepts": [
                    "حواس", "عقل", "شهود",
                    "معرفت وحیانی و شهود عارفانه"]},
                {"title": "درس ۸: نگاهی به تاریخچهٔ معرفت", "concepts": [
                    "دورۀ یونان باستان",
                    "دورۀ جدید اروپا",
                    "اعتبار حس و عقل، توجه به شهود",
                    "توجه به تجربه و توجه به عقل",
                    "نسبی‌گرایی و پوزیتیویسم"]},
            ]},
            {"chapter": "فصل سوم: انسان", "lessons": [
                {"title": "درس ۹: چیستی انسان (۱)", "concepts": [
                    "حقیقت انسان",
                    "معتقدین به روح و بدن",
                    "معتقدین به انسان تک‌ساحتی"]},
                {"title": "درس ۱۰: چیستی انسان (۲)", "concepts": [
                    "ابعاد وجودی انسان",
                    "حقیقت نورانی نفس"]},
                {"title": "درس ۱۱: انسان، موجود اخلاق‌گرا", "concepts": [
                    "اخلاق‌گرایی انسان",
                    "معیارهای اخلاقی"]},
            ]},
        ],
    },
    # ── فلسفه (۲) · پایهٔ دوازدهم · انسانی و معارف ───────────────────
    {
        "book_id": "P03", "book_code": "112226",
        "title": "فلسفه (۲) — انسانی",
        "grade": "12", "tracks": sorted(HUM_TRACKS),
        "outline": [
            {"chapter": "بخش نخست: پیرامون واقعیت و هستی", "lessons": [
                {"title": "درس ۱: هستی و چیستی", "concepts": [
                    "رابطهٔ هستی و چیستی",
                    "هستی و چیستی در فلسفه"]},
                {"title": "درس ۲: جهان ممکنات", "concepts": [
                    "مفاهیم امکان، ضرورت و امتناع",
                    "رابطۀ امکانی و رابطۀ امتناعی"]},
                {"title": "درس ۳: جهان علّی و معلولی", "concepts": [
                    "علت و معلول",
                    "رابطهٔ علّیت در جهان",
                    "دیدگاه فیلسوفان اروپایی و فلسفۀ مسلمان"]},
                {"title": "درس ۴: کدام تصویر از جهان؟", "concepts": [
                    "معانی اتفاق",
                    "رابطۀ ضروری و امکان پیش‌بینی رخدادها",
                    "تنظیم امور زندگی"]},
            ]},
            {"chapter": "بخش دوم: پیرامون خدا و عقل", "lessons": [
                {"title": "درس ۵: خدا در فلسفه (قسمت اول)", "concepts": [
                    "دورۀ یونان باستان",
                    "براهین اثبات وجود خدا",
                    "تبیین"]},
                {"title": "درس ۶: خدا در فلسفه (قسمت دوم)", "concepts": [
                    "دورۀ جدید اروپا",
                    "اگزیستانسیالیسم (اصالت وجود انسان)",
                    "براهین اثبات وجود خدا"]},
                {"title": "درس ۷: عقل در فلسفه (قسمت اول)", "concepts": [
                    "مقصود فیلسوفان از عقل",
                    "عقل در یونان باستان",
                    "عقل نظری و عقل عملی",
                    "علم نظری و علم عملی"]},
                {"title": "درس ۸: عقل در فلسفه (قسمت دوم)", "concepts": [
                    "عقل نزد فیلسوفان مسلمان",
                    "مراحل رشد عقل: عقل بالقوه (هیولایی)، بالملکه، بالفعل، بالمستفاد",
                    "تناقض‌گویی و تهافت"]},
            ]},
            {"chapter": "بخش سوم: نگاهی اجمالی به سیر فلسفه در جهان اسلام", "lessons": [
                {"title": "درس ۹: آغاز فلسفه در جهان اسلام", "concepts": [
                    "آغاز فلسفه در جهان اسلام",
                    "زمینه‌های رشد فلسفه",
                    "حیات عقلی و حیات فلسفی",
                    "فارابی",
                    "مدینۀ فاضله و مدینۀ جاهله"]},
                {"title": "درس ۱۰: دورهٔ میانی", "concepts": [
                    "دورۀ میانی",
                    "ابن سینا (شیخ‌الرئیس)",
                    "کتاب شفا، نجات، قانون و دانشنامۀ علایی",
                    "سهروردی و حکمت اشراق"]},
                {"title": "درس ۱۱: دوران متأخر", "concepts": [
                    "میرداماد و شیخ بهایی",
                    "مدرسۀ صفویه",
                    "ملاصدرا و حکمت متعالیه",
                    "کتاب اسفار اربعه و شواهد الربوبیه"]},
                {"title": "درس ۱۲: حکمت معاصر", "concepts": [
                    "حکمت معاصر",
                    "علامه طباطبایی",
                    "علامه ابوالحسن شعرانی",
                    "مکاتب مشاء، اشراق و متعالیه"]},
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
