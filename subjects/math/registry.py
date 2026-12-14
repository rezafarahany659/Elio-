"""Light-weight book registry for the mathematics assistant.

Only what the diagnostic needs: which books exist, who may open them, and a
chapter/lesson outline (titles only) that helps the model spread its questions
over the whole book. No textbook text, skill graph or prerequisite graph is
used: the diagnostic relies on the prompt and the model's own knowledge of the
Iranian curriculum.
"""
from __future__ import annotations

from subjects import common as _common

from subjects.taxonomy import TRACK_LABELS, GRADE_LABELS, SHARED_LABEL, accessible_grades

BOOKS = [{'book_id': 'S01',
  'title': 'ریاضی (۱)',
  'grade': '10',
  'tracks': ['experimental', 'math_physics'],
  'book_code': '110211',
  'outline': [{'chapter': 'مجموعه، الگو و دنباله',
               'lessons': ['مجموعه\u200cهای متناهی و نامتناهی',
                           'متمم یک مجموعه',
                           'الگو و دنباله',
                           'دنباله\u200cهای حسابی و هندسی']},
              {'chapter': 'مثلثات',
               'lessons': ['نسبت\u200cهای مثلثاتی', 'دایره مثلثاتی', 'روابط بین نسبت\u200cهای مثلثاتی']},
              {'chapter': 'توان\u200cهای گویا و عبارت\u200cهای جبری',
               'lessons': ['ریشه و توان', 'ریشه nام', 'توان\u200cهای گویا', 'عبارت\u200cهای جبری']},
              {'chapter': 'معادله\u200cها و نامعادله\u200cها',
               'lessons': ['معادله درجه دوم و روش\u200cهای مختلف حل آن', 'سهمی', 'تعیین علامت']},
              {'chapter': 'تابع',
               'lessons': ['مفهوم تابع و بازنمایی\u200cهای آن', 'دامنه و برد توابع', 'انواع تابع']},
              {'chapter': 'شمارش، بدون شمردن', 'lessons': ['شمارش', 'جایگشت', 'ترکیب']},
              {'chapter': 'آمار و احتمال',
               'lessons': ['احتمال یا اندازه\u200cگیری شانس',
                           'مقدمه\u200cای بر علم آمار، جامعه و نمونه',
                           'متغیر و انواع آن']}]},
 {'book_id': 'S02',
  'title': 'ریاضی و آمار (۱)',
  'grade': '10',
  'tracks': ['humanities'],
  'book_code': '110212',
  'outline': [{'chapter': 'معادلۀ درجۀ دوم',
               'lessons': ['معادله و مسائل توصیفی',
                           'حل معادلۀ درجۀ ۲ و کاربردها',
                           'معادله\u200cهای شامل عبارت\u200cهای گویا']},
              {'chapter': 'تابع',
               'lessons': ['مفهوم تابع', 'ضابطۀ جبری تابع', 'نمودار تابع خطی', 'نمودار تابع درجۀ ۲']},
              {'chapter': 'کار با داده\u200cهای آماری',
               'lessons': ['گردآوری داده\u200cها', 'معیارهای گرایش به مرکز', 'معیارهای پراکندگی']},
              {'chapter': 'نمایش داده\u200cها',
               'lessons': ['نمودارهای یک\u200cمتغیره', 'نمودارهای چندمتغیره']}]},
 {'book_id': 'S03',
  'title': 'هندسه (۱)',
  'grade': '10',
  'tracks': ['math_physics'],
  'book_code': '110213',
  'outline': [{'chapter': 'ترسیم\u200cهای هندسی و استدلال', 'lessons': ['ترسیم\u200cهای هندسی', 'استدلال']},
              {'chapter': 'قضیۀ تالس، تشابه و کاربردهای آن',
               'lessons': ['نسبت و تناسب در هندسه',
                           'قضیۀ تالس',
                           'تشابه مثلث\u200cها',
                           'کاربردهایی از قضیۀ تالس و تشابه مثلث\u200cها']},
              {'chapter': 'چندضلعی\u200cها',
               'lessons': ['چندضلعی\u200cها و ویژگی\u200cهایی از آن\u200cها', 'مساحت و کاربردهای آن']},
              {'chapter': 'تجسم فضایی', 'lessons': ['خط، نقطه و صفحه', 'تفکر تجسمی']}]},
 {'book_id': 'S04',
  'title': 'ریاضی (۲)',
  'grade': '11',
  'tracks': ['experimental'],
  'book_code': '111211',
  'outline': [{'chapter': 'هندسۀ تحلیلی و جبر',
               'lessons': ['هندسه تحلیلی',
                           'معادلۀ درجه دوم و تابع درجه ۲',
                           'معادله\u200cهای گویا و معادله\u200cهای رادیکالی']},
              {'chapter': 'هندسه',
               'lessons': ['ترسیم\u200cهای هندسی', 'استدلال و قضیۀ تالس', 'تشابه مثلث\u200cها']},
              {'chapter': 'تابع',
               'lessons': ['آشنایی با برخی از انواع توابع',
                           'وارون یک تابع و تابع یک\u200cبه\u200cیک',
                           'اعمال جبری روی توابع']},
              {'chapter': 'مثلثات',
               'lessons': ['واحدهای اندازه\u200cگیری زاویه',
                           'روابط تکمیلی بین نسبت\u200cهای مثلثاتی',
                           'توابع مثلثاتی']},
              {'chapter': 'توابع نمایی و لگاریتمی',
               'lessons': ['تابع نمایی و ویژگی\u200cهای آن',
                           'تابع لگاریتمی و ویژگی\u200cهای آن',
                           'نمودارها و کاربردهای توابع نمایی و لگاریتمی']},
              {'chapter': 'حد و پیوستگی', 'lessons': ['فرایندهای حدی', 'محاسبه حد توابع', 'پیوستگی']},
              {'chapter': 'آمار و احتمال', 'lessons': ['احتمال شرطی و پیشامدهای مستقل', 'آمار توصیفی']}]},
 {'book_id': 'S05',
  'title': 'ریاضی و آمار (۲)',
  'grade': '11',
  'tracks': ['humanities'],
  'book_code': '111212',
  'outline': [{'chapter': 'آشنایی با منطق و استدلال ریاضی',
               'lessons': ['گزاره\u200cها و ترکیب گزاره\u200cها', 'استدلال ریاضی']},
              {'chapter': 'تابع',
               'lessons': ['توابع ثابت، چندضابطه\u200cای و همانی',
                           'توابع پلکانی و قدرمطلقی',
                           'اعمال بر روی توابع']},
              {'chapter': 'آمار', 'lessons': ['شاخص\u200cهای آماری', 'سری\u200cهای زمانی']}]},
 {'book_id': 'S06',
  'title': 'هندسه (۲)',
  'grade': '11',
  'tracks': ['math_physics'],
  'book_code': '111213',
  'outline': [{'chapter': 'دایره',
               'lessons': ['مفاهیم اولیه و زاویه\u200cها در دایره',
                           'رابطه\u200cهای طولی در دایره',
                           'چندضلعی\u200cهای محاطی و محیطی']},
              {'chapter': 'تبدیل\u200cهای هندسی و کاربردها',
               'lessons': ['تبدیل\u200cهای هندسی', 'کاربرد تبدیل\u200cها']},
              {'chapter': 'روابط طولی در مثلث',
               'lessons': ['قضیۀ سینوس\u200cها',
                           'قضیۀ کسینوس\u200cها',
                           'قضیۀ نیمسازهای زوایای داخلی و محاسبۀ طول نیمسازها',
                           'قضیۀ هرون']}]},
 {'book_id': 'S07',
  'title': 'حسابان (۱)',
  'grade': '11',
  'tracks': ['math_physics'],
  'book_code': '111214',
  'outline': [{'chapter': 'جبر و معادله',
               'lessons': ['مجموع جمله\u200cهای دنباله\u200cهای حسابی و هندسی',
                           'معادله\u200cهای درجه دوم',
                           'معادله\u200cهای گویا و گنگ',
                           'قدرمطلق و ویژگی\u200cهای آن',
                           'آشنایی با هندسه تحلیلی']},
              {'chapter': 'تابع',
               'lessons': ['آشنایی بیشتر با تابع', 'انواع توابع', 'وارون تابع', 'اعمال روی توابع']},
              {'chapter': 'توابع نمایی و لگاریتمی',
               'lessons': ['تابع نمایی',
                           'تابع لگاریتمی و لگاریتم',
                           'ویژگی\u200cهای لگاریتم و حل معادله\u200cهای لگاریتمی']},
              {'chapter': 'مثلثات',
               'lessons': ['رادیان',
                           'نسبت\u200cهای مثلثاتی برخی زوایا',
                           'توابع مثلثاتی',
                           'روابط مثلثاتی مجموع و تفاضل زوایا']},
              {'chapter': 'حد و پیوستگی',
               'lessons': ['مفهوم حد و فرایندهای حدی',
                           'حدهای یک\u200cطرفه',
                           'قضایای حد',
                           'محاسبه حد توابع کسری',
                           'پیوستگی']}]},
 {'book_id': 'S08',
  'title': 'آمار و احتمال',
  'grade': '11',
  'tracks': ['math_physics'],
  'book_code': '111215',
  'outline': [{'chapter': 'آشنایی با مبانی ریاضیات',
               'lessons': ['آشنایی با منطق ریاضی', 'جبر مجموعه\u200cها']},
              {'chapter': 'احتمال',
               'lessons': ['مبانی احتمال',
                           'احتمال غیرهم\u200cشانس',
                           'احتمال شرطی',
                           'پیشامدهای مستقل و وابسته']},
              {'chapter': 'آمار توصیفی',
               'lessons': ['توصیف و نمایش داده\u200cها', 'معیارهای گرایش به مرکز', 'معیارهای پراکندگی']},
              {'chapter': 'آمار استنباطی', 'lessons': ['گردآوری داده\u200cها', 'برآورد']}]},
 {'book_id': 'S09',
  'title': 'ریاضی (۳)',
  'grade': '12',
  'tracks': ['experimental'],
  'book_code': '112211',
  'outline': [{'chapter': 'تابع',
               'lessons': ['توابع چندجمله\u200cای ـ توابع صعودی و نزولی', 'ترکیب توابع', 'تابع وارون']},
              {'chapter': 'مثلثات', 'lessons': ['تناوب و تانژانت', 'معادله\u200cهای مثلثاتی']},
              {'chapter': 'حد بی\u200cنهایت و حد در بی\u200cنهایت',
               'lessons': ['حد بی\u200cنهایت', 'حد در بی\u200cنهایت']},
              {'chapter': 'مشتق',
               'lessons': ['آشنایی با مفهوم مشتق', 'مشتق\u200cپذیری و پیوستگی', 'آهنگ تغییر']},
              {'chapter': 'کاربرد مشتق', 'lessons': ['اکسترمم\u200cهای تابع', 'بهینه\u200cسازی']},
              {'chapter': 'هندسه', 'lessons': ['تفکر تجسمی و آشنایی با مقاطع مخروطی', 'دایره']}]},
 {'book_id': 'S10',
  'title': 'ریاضی و آمار (۳)',
  'grade': '12',
  'tracks': ['humanities'],
  'book_code': '112212',
  'outline': [{'chapter': 'آمار و احتمال', 'lessons': ['شمارش', 'احتمال', 'چرخه آمار در حل مسائل']},
              {'chapter': 'الگوهای خطی', 'lessons': ['مدل\u200cسازی و دنباله', 'دنباله\u200cهای حسابی']},
              {'chapter': 'الگوهای غیرخطی',
               'lessons': ['دنبالۀ هندسی', 'ریشۀ nام و توان گویا', 'تابع نمایی']}]},
 {'book_id': 'S11',
  'title': 'هندسه (۳)',
  'grade': '12',
  'tracks': ['math_physics'],
  'book_code': '112213',
  'outline': [{'chapter': 'ماتریس و کاربردها',
               'lessons': ['ماتریس و اعمال روی ماتریس\u200cها', 'وارون ماتریس و دترمینان']},
              {'chapter': 'آشنایی با مقاطع مخروطی',
               'lessons': ['آشنایی با مقاطع مخروطی و مکان هندسی', 'دایره', 'بیضی و سهمی']},
              {'chapter': 'بردارها', 'lessons': ['معرفی فضای R³', 'ضرب داخلی و ضرب خارجی بردارها']}]},
 {'book_id': 'S12',
  'title': 'حسابان (۲)',
  'grade': '12',
  'tracks': ['math_physics'],
  'book_code': '112214',
  'outline': [{'chapter': 'تابع',
               'lessons': ['تبدیل نمودار توابع', 'تابع درجه سوم، توابع یکنوا و بخش\u200cپذیری و تقسیم']},
              {'chapter': 'مثلثات', 'lessons': ['تناوب و تانژانت', 'معادله\u200cهای مثلثاتی']},
              {'chapter': 'حدهای نامتناهی ـ حد در بی\u200cنهایت',
               'lessons': ['حدهای نامتناهی', 'حد در بی\u200cنهایت']},
              {'chapter': 'مشتق',
               'lessons': ['آشنایی با مفهوم مشتق',
                           'مشتق\u200cپذیری و پیوستگی',
                           'آهنگ متوسط تغییر و آهنگ لحظه\u200cای تغییر']},
              {'chapter': 'کاربردهای مشتق',
               'lessons': ['اکسترمم\u200cهای یک تابع و توابع صعودی و نزولی',
                           'جهت تقعر نمودار یک تابع و نقطۀ عطف آن',
                           'رسم نمودار تابع']}]},
 {'book_id': 'S13',
  'title': 'ریاضیات گسسته',
  'grade': '12',
  'tracks': ['math_physics'],
  'book_code': '112215',
  'outline': [{'chapter': 'آشنایی با نظریۀ اعداد',
               'lessons': ['استدلال ریاضی',
                           'بخش\u200cپذیری در اعداد صحیح',
                           'هم\u200cنهشتی در اعداد صحیح و کاربردها']},
              {'chapter': 'گراف و مدل\u200cسازی', 'lessons': ['معرفی گراف', 'مدل\u200cسازی با گراف']},
              {'chapter': 'ترکیبیات (شمارش)', 'lessons': ['ترکیبیات', 'روش\u200cهایی برای شمارش']}]}]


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
