# انتشار SDDesk روی اینترنت — راهنمای قدم‌به‌قدم

> این فایل فقط برای خودت است (در `.dockerignore` هست، داخل ایمیج نمی‌رود).

## قدم ۱ — آماده‌سازی کد ✅ انجام شد

| تغییر | فایل |
|---|---|
| `HOST` / `PORT` از متغیر محیطی خوانده می‌شود (پیش‌فرض `127.0.0.1:8765`) | `app.py` |
| متغیرهای محیطی بر `.env` **اولویت** دارند (قبلاً برعکس بود → روی هاست گوش نمی‌داد) | `app.py` |
| مسیر داده و لاگ قابل جابه‌جایی: `SDDESK_DATA_DIR` / `SDDESK_LOG_DIR` | `app.py` |
| ایمیج داکر | `Dockerfile` |
| `.env`، `data/`، `logs/` داخل ایمیج نمی‌روند | `.dockerignore` |

**تأیید شده:** با `HOST=0.0.0.0 PORT=8899` سرور واقعاً روی `0.0.0.0:8899` بالا آمد و
پایگاه‌داده در مسیر دلخواه ساخته شد. ۶۶ تست سبز.

---

## متغیرهای محیطی‌ای که هاست باید بگیرد

| متغیر | مقدار | لازم؟ |
|---|---|---|
| `OPENROUTER_API_KEY` | کلید واقعی | **بله** (وگرنه هیچ آزمونی کار نمی‌کند) |
| `HOST` | `0.0.0.0` | بله |
| `PORT` | پلتفرم خودش می‌دهد | معمولاً خودکار |
| `SDDESK_ADMIN_EMAIL` | ایمیل مدیر جدید | بله |
| `SDDESK_ADMIN_PASSWORD` | رمز مدیر جدید | **بله** |
| `SDDESK_STUDENT_PASSWORD` | رمز مشترک ۱۰ حساب دمو | بله |
| `SDDESK_SECURE_COOKIES` | `1` (چون روی HTTPS هستی) | **بله** |
| `SDDESK_DATA_DIR` | مسیر والیوم، مثلاً `/data` | اگر والیوم داری |
| `PRIMARY_PROVIDER` | `openrouter` | خیر |
| `OPENROUTER_MODEL` | مدل دلخواه | خیر |

**هرگز `.env` را همراه پروژه نفرست.** کلید و رمزها فقط در Environment هاست وارد می‌شوند.

**حساب‌هایی که خودکار ساخته می‌شوند (اولین اجرا):**

| ایمیل | نقش | پایه / رشته |
|---|---|---|
| `modir@sddesk.local` (یا `SDDESK_ADMIN_EMAIL`) | مدیر | — |
| `present1@sddesk.local` — «ارائه ۱» | دانش‌آموز | دوازدهم / ریاضی‌فیزیک |
| `present2@sddesk.local` — «ارائه ۲» | دانش‌آموز | دوازدهم / علوم انسانی |
| `student1..8@sddesk.local` — «دانش‌آموز ۱..۸» | دانش‌آموز | پخش‌شده روی پایه‌های ۱۰–۱۲ و سه رشته |

رمز همهٔ دانش‌آموزان `SDDESK_STUDENT_PASSWORD` است. **حساب منتور را از همین‌ها بده** —
مثلاً `present1` برای نمایش و `present2` برای دیدن دستیارهای انسانی. هیچ‌کدام دسترسی مدیر ندارند.

---

## قدم ۲ — انتخاب هاست (تصمیم تو)

| گزینه | هزینه | دیسک ماندگار | سختی |
|---|---|---|---|
| **Render** (Docker) | رایگان، ولی بعد از ۱۵ دقیقه بی‌کاری می‌خوابد | ندارد (رایگان) | آسان |
| **Hugging Face Spaces** (Docker) | رایگان، بدون کارت بانکی | دارد (پایدار) | آسان |
| **VPS** (سرور مجازی) | ماهانه ~۵ دلار | دارد | متوسط |

بدون دیسک ماندگار، حساب‌ها و آزمون‌های ذخیره‌شده با هر ری‌استارت **پاک می‌شوند** —
برای نمایش به منتور بد نیست، ولی برای استفادهٔ واقعی نه.

---

## قدم ۳ — گذاشتن کد روی GitHub

```bash
cd SDDesk_v3
git init
git add .
git commit -m "SDDesk v3 — diagnostic + improvement engine"
git branch -M main
git remote add origin <آدرس ریپوی خودت>
git push -u origin main
```

قبل از `git add` مطمئن شو `.env` جزو فایل‌های اضافه‌شده **نیست** (`git status`).

---

## قدم ۴ — ساخت سرویس

- **Render:** New → Web Service → ریپو → Runtime: Docker → کلید `OPENROUTER_API_KEY` را
  در Environment بگذار → Create.
- **Hugging Face Spaces:** New Space → SDK: Docker → ریپو را وصل کن → Secret با نام
  `OPENROUTER_API_KEY` → Storage: Persistent (اختیاری).
- **VPS:**
  ```bash
  git clone <ریپو> && cd SDDesk_v3
  export OPENROUTER_API_KEY=... HOST=0.0.0.0 PORT=8765
  nohup python app.py > run.log 2>&1 &
  ```

---

## قدم ۵ — تست بعد از انتشار

1. `https://<آدرس>/api/health` → باید `"api_key_configured": true` بدهد.
2. `https://<آدرس>/` → باید صفحهٔ معرفی (Landing) بیاید؛ `https://<آدرس>/app` → خود برنامه.
3. ورود با `SDDESK_ADMIN_EMAIL` / `SDDESK_ADMIN_PASSWORD` (مدیر).
4. ورود با `present1@sddesk.local` / `SDDESK_STUDENT_PASSWORD` (نمایش دانش‌آموز).
5. یک آزمون کوتاه بده و ببین بخش «حالا برای بهتر شدن» می‌آید.

> **نکتهٔ امنیتی:** اگر `SDDESK_ADMIN_PASSWORD` را روی هاست ست نکنی، رمز پیش‌فرض
> توسعهٔ محلی (`Modir@1405`) فعال می‌ماند. **قبل از عمومی‌کردن آدرس، حتماً این دو
> متغیر رمز را روی هاست ست کن.**
