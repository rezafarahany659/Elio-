from __future__ import annotations

import json
import logging
import mimetypes
import os
import hashlib
import hmac
import secrets
import http.cookies
from contextlib import contextmanager
import re
import sqlite3
import tempfile
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote
from urllib.request import Request as URLRequest, urlopen

import learning_memory
import subjects as subject_catalog
from subjects import common as subject_common
from subjects import improvement as improvement_engine
from subjects.taxonomy import GRADE_LABELS, TRACK_LABELS, valid_grade_track

# The diagnostic engine is subject-independent; each subject package carries its
# own book registry and its own system prompt. Loading is lazy and cached.
MATH_SUBJECT = subject_catalog.load_subject("math")

# Backwards compatibility: the default system prompt is the mathematics one
# unless a session names another subject.
SYSTEM_PROMPT = MATH_SUBJECT.system_prompt

# Backwards-compatible module-level aliases for the mathematics registry. They
# are the same functions the registry exposes; nothing is copied or duplicated.
eligible_books = MATH_SUBJECT.registry.eligible_books
all_books = MATH_SUBJECT.registry.all_books
get_course = MATH_SUBJECT.registry.get_course
get_any_course = MATH_SUBJECT.registry.get_any_course
book_outline_text = MATH_SUBJECT.registry.book_outline_text
get_catalog_stats = MATH_SUBJECT.registry.get_catalog_stats


def catalog_stats() -> dict:
    """Book totals per subject, plus a grand total kept under the old key."""
    per_subject = {}
    for item in subject_catalog.list_subjects():
        try:
            per_subject[item["subject_id"]] = subject_catalog.load_subject(item["subject_id"]).registry.get_catalog_stats()["books"]
        except Exception:
            logging.exception("subject catalog failed: %s", item["subject_id"])
            per_subject[item["subject_id"]] = 0
    return {"books": sum(per_subject.values()), "books_by_subject": per_subject}


def subject_or_404(subject_id):
    """Resolve a subject id, or None when it is not a registered subject."""
    meta = subject_catalog.get_subject_meta(str(subject_id or "").strip().lower())
    return subject_catalog.load_subject(meta["subject_id"]) if meta else None


def session_courses(row, subject) -> list[dict]:
    """Every book a stored session was started with (multi-book aware)."""
    ids = session_course_ids(row)
    courses = []
    for cid in ids:
        course = subject.registry.get_any_course(cid)
        if course:
            courses.append(subject_common.public_course(course, subject.registry))
    return courses


def session_course_ids(row) -> list[str]:
    """Stored book ids, falling back to the single-book column of old sessions."""
    return subject_common.normalize_course_ids(row["course_ids"]) or subject_common.normalize_course_ids(row["course_id"])


def session_state(row, model: str, answered: int, subject) -> dict:
    """Compact session state persisted with every turn."""
    ids = session_course_ids(row)
    return {
        "model": model,
        "answered": answered,
        "course_id": ids[0] if ids else "",
        "course_ids": ids,
        "subject_id": subject.subject_id,
    }


def build_start_message(courses, excluded: str, subject=None) -> str:
    """Opening user turn. Accepts one course dict or a list of them.

    Kept as an app-level function because existing callers and tests use it; the
    wording itself lives in subjects/common.py so every subject shares it.
    """
    loaded = subject
    if loaded is None:
        # Never assume maths: infer the owning subject from the selected book so
        # a caller that omits `subject` cannot send maths outlines to the model.
        items = courses if isinstance(courses, (list, tuple)) else [courses]
        first = next((c for c in items if c), None) or {}
        loaded = subject_catalog.subject_for_course(first.get("book_id")) or MATH_SUBJECT
    return subject_common.build_start_message(loaded.registry, courses, excluded)

ROOT = Path(__file__).resolve().parent
# Deployment: on a hosted platform the container filesystem is usually
# read-only or wiped on redeploy, so both writable directories can be moved
# onto a mounted volume with SDDESK_DATA_DIR / SDDESK_LOG_DIR.
DATA_DIR = Path(os.getenv("SDDESK_DATA_DIR") or (ROOT / "data"))
LOG_DIR = Path(os.getenv("SDDESK_LOG_DIR") or (ROOT / "logs"))
ENV_FILE = ROOT / ".env"
DB_FILE = DATA_DIR / "sddesk.sqlite3"
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_MODEL = "openrouter/free"
PROVIDERS = {
    "openrouter": {
        "label": "OpenRouter",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
        "default_model": "openrouter/free",
    },
    "deepseek": {
        "label": "DeepSeek",
        "url": "https://api.deepseek.com/chat/completions",
        "key_env": "DEEPSEEK_API_KEY",
        "model_env": "DEEPSEEK_MODEL",
        "default_model": "deepseek-flash",
    },
}
PORT_DEFAULT = "8765"
MAX_ANSWERS = 7
DAY_LABELS = {
    "sat": "شنبه", "sun": "یکشنبه", "mon": "دوشنبه", "tue": "سه‌شنبه",
    "wed": "چهارشنبه", "thu": "پنجشنبه", "fri": "جمعه",
}


def load_dotenv(path: Path, override: bool = True) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if override or key not in os.environ:
            os.environ[key] = value


load_dotenv(ENV_FILE, override=False)
logging.basicConfig(
    filename=LOG_DIR / "sddesk.log", level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8"
)


@contextmanager
def db_conn():
    # timeout/busy_timeout: the threaded server writes from several threads;
    # without them a concurrent write raises "database is locked" immediately.
    con = sqlite3.connect(DB_FILE, timeout=30)
    con.execute("PRAGMA busy_timeout=30000")
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return salt.hex() + "$" + digest.hex()


def password_matches(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 240000).hex()
        return hmac.compare_digest(actual, digest_hex)
    except Exception:
        return False


def init_db() -> None:
    with db_conn() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
          display_name TEXT NOT NULL, password_hash TEXT NOT NULL,
          role TEXT NOT NULL DEFAULT 'student', active INTEGER NOT NULL DEFAULT 1,
          grade TEXT NOT NULL DEFAULT '', track TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
          token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL,
          expires_at TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
          id TEXT PRIMARY KEY, title TEXT NOT NULL, due_date TEXT NOT NULL DEFAULT '',
          priority TEXT NOT NULL DEFAULT 'normal', done INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS schedule_items (
          id TEXT PRIMARY KEY, day TEXT NOT NULL, title TEXT NOT NULL,
          start_time TEXT NOT NULL DEFAULT '', end_time TEXT NOT NULL DEFAULT '',
          location TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS math_diagnostics (
          id TEXT PRIMARY KEY, grade TEXT NOT NULL, track TEXT NOT NULL, course_id TEXT NOT NULL DEFAULT '',
          excluded_topics TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'active',
          turns INTEGER NOT NULL DEFAULT 0, messages_json TEXT NOT NULL,
          state_json TEXT NOT NULL, question_json TEXT NOT NULL,
          report_json TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        """)
        learning_memory.ensure_schema(con)
        # Safe in-place migration: preserve old accounts and sessions.
        user_columns = {row[1] for row in con.execute("PRAGMA table_info(users)").fetchall()}
        if "grade" not in user_columns:
            con.execute("ALTER TABLE users ADD COLUMN grade TEXT NOT NULL DEFAULT ''")
        if "track" not in user_columns:
            con.execute("ALTER TABLE users ADD COLUMN track TEXT NOT NULL DEFAULT ''")
        diag_columns = {row[1] for row in con.execute("PRAGMA table_info(math_diagnostics)").fetchall()}
        if "report_json" not in diag_columns:
            con.execute("ALTER TABLE math_diagnostics ADD COLUMN report_json TEXT NOT NULL DEFAULT ''")
        if "course_id" not in diag_columns:
            con.execute("ALTER TABLE math_diagnostics ADD COLUMN course_id TEXT NOT NULL DEFAULT ''")
        if "subject_id" not in diag_columns:
            con.execute("ALTER TABLE math_diagnostics ADD COLUMN subject_id TEXT NOT NULL DEFAULT 'math'")
        if "course_ids" not in diag_columns:
            con.execute("ALTER TABLE math_diagnostics ADD COLUMN course_ids TEXT NOT NULL DEFAULT ''")
        # Existing active sessions from the old fixed humanities build are legacy S02 sessions.
        con.execute("UPDATE math_diagnostics SET course_id='S02' WHERE course_id='' AND grade='10' AND track='humanities'")
        # Sessions written before multi-book support belong to the mathematics
        # assistant and covered exactly one book; seed the new column from it.
        con.execute("UPDATE math_diagnostics SET course_ids=course_id WHERE course_ids='' AND course_id<>''")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # Retire accounts from earlier releases whose password is still the old
        # published default. That credential pair must not survive on a public
        # host, and such a row can only be a leftover demo account. Accounts
        # whose password was already changed are left untouched.
        legacy_defaults = [("admin@sddesk.local", "Admin@12345")] + [
            (f"student{i}@sddesk.local", "Student@12345") for i in (1, 2, 3)
        ]
        for email, default_password in legacy_defaults:
            row = con.execute("SELECT id, password_hash FROM users WHERE email=?", (email,)).fetchone()
            if row and password_matches(default_password, row["password_hash"]):
                # Only tables that already have a user_id column can be cleaned
                # here; the column migration runs after admin resolution below.
                for table in ("sessions", "tasks", "schedule_items", "math_diagnostics"):
                    cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
                    if "user_id" in cols:
                        con.execute(f"DELETE FROM {table} WHERE user_id=?", (row["id"],))
                con.execute("DELETE FROM users WHERE id=?", (row["id"],))
        # Credentials are NEVER hardcoded for deployment: the first boot reads
        # them from the environment, and the built-in values exist only so a
        # local run works out of the box. Set SDDESK_ADMIN_EMAIL /
        # SDDESK_ADMIN_PASSWORD / SDDESK_STUDENT_PASSWORD on the host.
        admin_email = (os.getenv("SDDESK_ADMIN_EMAIL") or "modir@sddesk.local").strip().lower()
        admin_password = os.getenv("SDDESK_ADMIN_PASSWORD") or "Modir@1405"
        student_password = os.getenv("SDDESK_STUDENT_PASSWORD") or "Danesh@1405"
        admin = con.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone()
        if not admin:
            admin_id = str(uuid.uuid4())
            con.execute("INSERT INTO users(id,email,display_name,password_hash,role,active,created_at) VALUES(?,?,?,?,?,?,?)",
                        (admin_id, admin_email, "مدیر سیستم", password_hash(admin_password), "admin", 1, now))
        else:
            admin_id = admin["id"]
        for table in ("tasks", "schedule_items", "math_diagnostics"):
            cols = {row[1] for row in con.execute(f"PRAGMA table_info({table})").fetchall()}
            if "user_id" not in cols:
                con.execute(f"ALTER TABLE {table} ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")
            con.execute(f"UPDATE {table} SET user_id=? WHERE user_id='' OR user_id IS NULL", (admin_id,))
        # Import historical conversations once so older exams are visible in
        # the same structured history as newly created exams.
        learning_memory.backfill_legacy_sessions(con)
        # Ten demo student accounts. «ارائه ۱» and «ارائه ۲» are the two
        # accounts meant to be handed to a presenter/mentor; the rest are plain
        # students. Together they cover every grade and all three tracks, so
        # every assistant has at least one account that can open its books.
        demo_users = [
            ("present1@sddesk.local", "ارائه ۱", "12", "math_physics"),
            ("present2@sddesk.local", "ارائه ۲", "12", "humanities"),
            ("student1@sddesk.local", "دانش‌آموز ۱", "10", "humanities"),
            ("student2@sddesk.local", "دانش‌آموز ۲", "11", "experimental"),
            ("student3@sddesk.local", "دانش‌آموز ۳", "12", "math_physics"),
            ("student4@sddesk.local", "دانش‌آموز ۴", "10", "experimental"),
            ("student5@sddesk.local", "دانش‌آموز ۵", "10", "math_physics"),
            ("student6@sddesk.local", "دانش‌آموز ۶", "11", "humanities"),
            ("student7@sddesk.local", "دانش‌آموز ۷", "11", "math_physics"),
            ("student8@sddesk.local", "دانش‌آموز ۸", "12", "experimental"),
        ]
        for email, name, grade, track in demo_users:
            if not con.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                con.execute("INSERT INTO users(id,email,display_name,password_hash,role,active,grade,track,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                            (str(uuid.uuid4()), email, name, password_hash(student_password), "student", 1, grade, track, now))


init_db()


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def preferred_provider() -> str:
    value = os.getenv("PRIMARY_PROVIDER", "openrouter").strip().lower()
    return value if value in PROVIDERS else "openrouter"


def provider_key(provider: str) -> str:
    return os.getenv(PROVIDERS[provider]["key_env"], "").strip()


def configured_provider(provider: str) -> bool:
    return bool(provider_key(provider))


def active_provider() -> str:
    """Use the preferred provider; fall back only when its key is empty."""
    preferred = preferred_provider()
    if configured_provider(preferred):
        return preferred
    fallback = "deepseek" if preferred == "openrouter" else "openrouter"
    return fallback if configured_provider(fallback) else preferred


def current_model(provider: str | None = None) -> str:
    provider = provider or active_provider()
    config = PROVIDERS[provider]
    return os.getenv(config["model_env"], "").strip() or config["default_model"]


def provider_status() -> dict:
    active = active_provider()
    return {
        "provider": PROVIDERS[active]["label"],
        "provider_id": active,
        "model": current_model(active),
        "api_key_configured": configured_provider(active),
        "any_api_key_configured": any(configured_provider(name) for name in PROVIDERS),
        "primary_provider": preferred_provider(),
    }


def save_env_config(
    *, openrouter_api_key: str | None = None, deepseek_api_key: str | None = None,
    openrouter_model: str | None = None, deepseek_model: str | None = None,
    primary: str | None = None, clear_openrouter_key: bool = False,
    clear_deepseek_key: bool = False,
) -> None:
    existing: dict[str, str] = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            existing[k.strip()] = v.strip().strip('"').strip("'")

    key_updates = {
        "OPENROUTER_API_KEY": (openrouter_api_key, clear_openrouter_key),
        "DEEPSEEK_API_KEY": (deepseek_api_key, clear_deepseek_key),
    }
    for env_name, (new_value, should_clear) in key_updates.items():
        if should_clear:
            existing[env_name] = ""
        elif new_value:
            existing[env_name] = new_value.strip()
        else:
            existing.setdefault(env_name, "")

    if openrouter_model is not None:
        existing["OPENROUTER_MODEL"] = openrouter_model.strip()
    if deepseek_model is not None:
        existing["DEEPSEEK_MODEL"] = deepseek_model.strip()
    if primary is not None:
        existing["PRIMARY_PROVIDER"] = primary

    existing.setdefault("OPENROUTER_MODEL", "")
    existing.setdefault("DEEPSEEK_MODEL", "")
    existing.setdefault("PRIMARY_PROVIDER", "openrouter")
    existing.setdefault("API_TIMEOUT_SECONDS", "90")
    existing.setdefault("HOST", "127.0.0.1")
    existing.setdefault("PORT", PORT_DEFAULT)
    contents = "# ELIO shared server settings. Keep this file private.\n" + "\n".join(f"{k}={v}" for k, v in existing.items()) + "\n"
    # Create the temp file next to .env itself: os.replace() cannot move a file
    # across volumes (WinError 17) when ROOT and ENV_FILE live on different drives.
    fd, tmp = tempfile.mkstemp(prefix=".env.", dir=str(ENV_FILE.parent), text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(contents)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, ENV_FILE)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    load_dotenv(ENV_FILE, override=True)


def request_provider(payload: dict, timeout: int, provider: str | None = None) -> dict:
    provider = provider or active_provider()
    config = PROVIDERS[provider]
    key = provider_key(provider)
    if not key:
        raise RuntimeError(
            "هیچ کلید API فعالی ثبت نشده است. مدیر باید کلید OpenRouter یا DeepSeek را در تنظیمات وارد کند."
        )

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if provider == "openrouter":
        headers["HTTP-Referer"] = "http://127.0.0.1:8765"
        headers["X-Title"] = "ELIO"

    request = URLRequest(
        config["url"],
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    label = config["label"]
    try:
        with urlopen(request, timeout=timeout) as response:
            try:
                parsed = json.loads(response.read().decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as exc:
                # A malformed body must go through the RuntimeError failover path
                # in call_model (try the backup provider), not crash as a 502.
                raise RuntimeError(f"{label}: پاسخ نامعتبر از سرویس دریافت شد (بدنهٔ JSON خوانا نبود).") from exc
            if not isinstance(parsed, dict):
                raise RuntimeError(f"{label}: پاسخ نامعتبر از سرویس دریافت شد (ساختار غیرمنتظره).")
            return parsed
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            error_obj = json.loads(raw).get("error", {})
            detail = error_obj.get("message", raw) if isinstance(error_obj, dict) else str(error_obj)
        except Exception:
            detail = raw[:1200]
        raise RuntimeError(f"{label} ({exc.code}): {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"ارتباط با {label} برقرار نشد: {exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError(f"مهلت پاسخ {label} تمام شد؛ دوباره تلاش کن.") from exc


def should_failover_provider(message: str) -> bool:
    """Return True for provider/account/network failures where the other API may work."""
    text = str(message or "").lower()
    if re.search(r"\((?:401|402|403|408|409|425|429|5\d\d)\)", text):
        return True
    return any(token in text for token in (
        "ارتباط با ", "مهلت پاسخ", "پاسخ نامعتبر از سرویس", "timed out", "timeout", "connection reset",
        "connection refused", "remote end closed", "temporary failure",
    ))


def parse_json_output(value: str) -> dict:
    raw = (value or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    try:
        result = json.loads(raw)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        result = json.loads(raw[start:end + 1])
        if isinstance(result, dict):
            return result
    raise ValueError("مدل پاسخ JSON معتبر نداد. دوباره تلاش کن یا مدل دیگری انتخاب کن.")


COMPACT_RETRY_HINT = (
    "خروجی قبلی به‌خاطر طول زیاد ناقص ماند. همان کار را دوباره انجام بده، اما JSON را فشرده‌تر بنویس: "
    "متن‌ها کوتاه، بدون توضیح اضافه، و اگر گزارش نهایی است حداکثر ۳ یافته با شاهدهای کوتاه. "
    "فقط یک JSON معتبر برگردان."
)


def output_token_limit(boost: bool = False) -> int:
    """Max output tokens (reasoning tokens count too on thinking models).

    Set MAX_OUTPUT_TOKENS in .env to change it. The default is higher than the
    old fixed 8000 because the final report was getting cut off.
    """
    try:
        base = int(os.getenv("MAX_OUTPUT_TOKENS", "16000"))
    except ValueError:
        base = 16000
    base = max(2000, min(base, 64000))
    return min(base * 2, 64000) if boost else base


def call_model(messages: list[dict], *, json_mode: bool = True, task: str = "diagnostic", system_context: str | None = None, system_prompt: str | None = None, _retry: bool = False):
    load_dotenv(ENV_FILE, override=True)
    primary = active_provider()
    if not any(configured_provider(name) for name in PROVIDERS):
        raise RuntimeError("هیچ کلید API ثبت نشده است. مدیر باید کلید OpenRouter یا DeepSeek را در تنظیمات وارد کند.")
    try:
        timeout = max(20, min(int(os.getenv("API_TIMEOUT_SECONDS", "90")), 240))
    except ValueError:
        timeout = 90

    if task == "connection_test":
        # A connectivity check must not invoke the diagnostic engine or ask the
        # model to invent a diagnostic question without a selected textbook.
        system_content = (
            "You are checking API connectivity only. Reply with exactly this one "
            "Persian word and nothing else: سلام"
        )
    else:
        # Each subject package carries its own brain; the default is mathematics.
        system_content = system_prompt or SYSTEM_PROMPT
        if system_context:
            system_content += "\n\nPRIVATE SESSION CONTEXT — INTERNAL ONLY; NEVER SHOW TO THE STUDENT\n" + system_context
    outgoing = [{"role": "system", "content": system_content}]
    outgoing += json.loads(json.dumps(messages, ensure_ascii=False))
    candidates = [primary]
    alternate = "deepseek" if primary == "openrouter" else "openrouter"
    if configured_provider(alternate):
        candidates.append(alternate)

    response = None
    model = ""
    used_provider = primary
    provider_errors = []
    for index, provider in enumerate(candidates):
        model = current_model(provider)
        payload = {"model": model, "messages": outgoing, "max_tokens": output_token_limit(boost=_retry)}
        if provider == "deepseek":
            # Thinking is enabled by default by DeepSeek; these fields make the
            # intended high reasoning effort explicit and avoid a no-op temperature.
            payload["thinking"] = {"type": "enabled"}
            effort = os.getenv("REASONING_EFFORT", "high").strip().lower()
            payload["reasoning_effort"] = effort if effort in ("low", "medium", "high", "max") else "high"
        else:
            payload["temperature"] = 0.3
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            try:
                response = request_provider(payload, timeout, provider)
            except RuntimeError as exc:
                lowered = str(exc).lower()
                if json_mode and any(word in lowered for word in ("response_format", "json_object", "structured output", "unsupported")):
                    payload.pop("response_format", None)
                    response = request_provider(payload, timeout, provider)
                else:
                    raise
            used_provider = provider
            break
        except RuntimeError as exc:
            provider_errors.append(f"{PROVIDERS[provider]['label']}: {exc}")
            if index + 1 < len(candidates) and should_failover_provider(str(exc)):
                logging.warning("AI provider failover: %s failed; trying %s", provider, candidates[index + 1])
                continue
            raise RuntimeError("\n\n".join(provider_errors)) from exc

    if response is None:
        raise RuntimeError("هیچ‌یک از سرویس‌های هوش مصنوعی پاسخ ندادند.\n" + "\n".join(provider_errors))

    choices = response.get("choices") or []
    if not choices:
        raise RuntimeError(f"{PROVIDERS[used_provider]['label']} پاسخ قابل استفاده‌ای برنگرداند.")
    choice = choices[0]
    finish_reason = choice.get("finish_reason")
    if finish_reason == "length":
        if json_mode and not _retry:
            # One automatic retry: same conversation (caller's history is not
            # touched), compact-output hint and a larger token budget.
            logging.warning("Model output hit the length limit (%s); retrying once in compact mode.", task)
            return call_model(
                list(messages) + [{"role": "user", "content": COMPACT_RETRY_HINT}],
                json_mode=json_mode, task=f"{task}_compact",
                system_context=system_context, system_prompt=system_prompt, _retry=True,
            )
        raise RuntimeError(
            f"پاسخ مدل {PROVIDERS[used_provider]['label']} به محدودیت طول خروجی رسید و کامل نشد؛ دوباره تلاش کن."
        )
    content = choice.get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    content = str(content or "").strip()
    if not content:
        raise RuntimeError(f"{PROVIDERS[used_provider]['label']} پاسخ خالی برگرداند؛ مدل یا محدودیت ارائه‌دهنده را بررسی کن.")
    used_model = response.get("model") or model
    if not json_mode:
        return content, used_model
    try:
        return parse_json_output(content), used_model
    except Exception:
        safe_task = re.sub(r"[^a-zA-Z0-9_-]+", "_", task)[:36]
        log_path = LOG_DIR / f"invalid_json_{safe_task}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        log_path.write_text(content[:50000], encoding="utf-8")
        raise ValueError(f"پاسخ مدل JSON معتبر نبود؛ متن خام در {log_path.relative_to(ROOT)} ذخیره شد.")

def is_placeholder_question(value: object) -> bool:
    """Detect schema-example text mistakenly returned as a real question."""
    raw = str(value or "").strip()
    normalized = re.sub(r"[\s\u200c\u200f\u200e]+", "", raw)
    normalized = normalized.strip(" .،؛:!?؟…-—\"'«»")
    known = {
        "متنسؤالبعدیبهفارسی",
        "متنسوالبعدیبهفارسی",
        "سؤالبعدیبهفارسی",
        "سوالبعدیبهفارسی",
        "متنسؤال",
        "متنسوال",
    }
    if normalized in known:
        return True
    return ("متنسؤال" in normalized or "متنسوال" in normalized) and "بعدی" in normalized and len(normalized) < 80


def is_unusable_question(value: object) -> bool:
    """Reject placeholders and questions that refer to missing equations/tables/figures."""
    raw = str(value or "").strip()
    if not raw or is_placeholder_question(raw):
        return True
    dangling_reference = re.search(
        r"(?:این|همین)\s*(?:معادله|معادلات|تابع|عبارت|نمودار|جدول|اعداد)|"
        r"(?:معادله|معادلات|تابع|عبارت|نمودار|جدول|شکل)[ٔۀ‌\s]*(?:زیر|بالا)",
        raw,
    )
    has_embedded_math = bool(
        re.search(r"[۰-۹0-9]", raw)
        or re.search(r"[=+×÷*/^]", raw)
        or re.search(r"\\\(|\\\[|[a-zA-Z]\s*\(", raw)
    )
    return bool(dangling_reference and not has_embedded_math)


QUESTION_REPAIR_MESSAGE = (
    "اصلاح خروجی: سؤال قبلی ناقص بود یا به یک معادله/تابع/جدول/نمودار اشاره می‌کرد که در متن سؤال وجود نداشت. "
    "دقیقاً یک سؤال مستقل، روشن و متناسب با همان پایه، رشته و کتاب انتخاب‌شده برای ادامهٔ همین آزمون بنویس. "
    "هر عدد، رابطه، معادله یا داده‌ای که برای حل لازم است باید داخل خود next_question بیاید. "
    "از عبارت‌های مبهمی مثل «این معادلات» یا «جدول زیر» بدون نمایش خود آن‌ها استفاده نکن. "
    "فقط JSON مطابق قالب قبلی را برگردان."
)


def call_diagnostic_model(messages: list[dict], *, task: str, system_prompt: str | None = None):
    """Call the diagnostic model and repair a placeholder/incomplete question once.

    The diagnostic prompt itself stays untouched. The correction is a normal
    conversation turn, so the stored history works exactly as before.
    """
    result, model = call_model(messages, json_mode=True, task=task, system_prompt=system_prompt)
    if result.get("status") != "complete" and is_unusable_question(result.get("next_question")):
        messages.append({"role": "assistant", "content": json.dumps(result, ensure_ascii=False)})
        messages.append({"role": "user", "content": QUESTION_REPAIR_MESSAGE})
        result, model = call_model(messages, json_mode=True, task=f"{task}_question_repair", system_prompt=system_prompt)
    if result.get("status") != "complete" and is_unusable_question(result.get("next_question")):
        raise ValueError(
            "مدل پس از تلاش دوباره هم سؤال کامل و مستقل نساخت. پاسخ قبلی ثبت نشده است؛ دوباره تلاش کن یا مدل دیگری انتخاب کن."
        )
    return result, model


def read_json_body(handler) -> dict:
    try:
        length = int(handler.headers.get("Content-Length", "0"))
    except ValueError as exc:
        raise ValueError("طول درخواست معتبر نیست.") from exc
    if length < 0 or length > 256 * 1024:
        raise ValueError("حجم درخواست بیش از حد مجاز است.")
    raw = handler.rfile.read(length) if length else b"{}"
    try:
        value = json.loads(raw.decode("utf-8"))
        return value if isinstance(value, dict) else {}
    except Exception as exc:
        raise ValueError("ساختار JSON درخواست معتبر نیست.") from exc


CONFIDENCE_LABELS = {
    "high": "بالا", "medium": "متوسط", "low": "پایین",
    "بالا": "بالا", "متوسط": "متوسط", "پایین": "پایین",
}


def _as_list(value, limit: int = 8, item_limit: int = 400) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        text = item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)
        text = text.strip()
        if text:
            out.append(text[:item_limit])
        if len(out) >= limit:
            break
    return out


def normalize_report(result: dict, turns: int, forced_stop: bool = False, course: dict | None = None,
                     courses: list[dict] | None = None, subject=None) -> dict:
    report = result.get("report") if isinstance(result.get("report"), dict) else {}
    if not report and any(k in result for k in ("summary", "findings")):
        # Some models put the report fields at the top level.
        report = {k: result[k] for k in ("summary", "findings", "covered_topics", "unresolved", "not_tested", "limitations") if k in result}
    if not report:
        report = {
            "summary": "گزارش بر اساس شواهد محدود گفت‌وگو تهیه شد.",
            "findings": [],
            "unresolved": ["برای نتیجه‌گیری دقیق‌تر، شواهد بیشتری لازم است."],
            "not_tested": [],
            "limitations": "ساختار گزارش کامل از مدل دریافت نشد؛ این نتیجه قطعی نیست.",
        }
    findings = []
    for item in report.get("findings") if isinstance(report.get("findings"), list) else []:
        if not isinstance(item, dict):
            continue
        skill = str(item.get("skill") or "").strip()
        if not skill:
            continue
        label = CONFIDENCE_LABELS.get(str(item.get("confidence") or "").strip().lower(), "پایین")
        findings.append({
            "skill": skill[:300],
            "topic": str(item.get("topic") or "").strip()[:300],
            "confidence": label,
            "evidence": _as_list(item.get("evidence"), 4),
            "counterevidence": _as_list(item.get("counterevidence"), 4),
            "alternatives": _as_list(item.get("alternatives"), 4),
        })
    normalized = {
        "summary": str(report.get("summary") or "گزارش تشخیص آماده شد.").strip(),
        "findings": findings,
        "covered_topics": _as_list(report.get("covered_topics"), 10, 200),
        "unresolved": _as_list(report.get("unresolved"), 8),
        "not_tested": _as_list(report.get("not_tested"), 8),
        "limitations": str(report.get("limitations") or "این گزارش بر اساس شواهد همین آزمون کوتاه است.").strip(),
        "turns": turns,
    }
    items = list(courses) if courses else ([course] if course else [])
    if items:
        first = items[0]
        normalized.update({
            "course_id": first.get("course_id", ""),
            "course_ids": [c.get("course_id", "") for c in items],
            "book": "، ".join(c.get("title", "") for c in items if c.get("title")),
            "books": [
                {
                    "book_id": c.get("book_id", ""),
                    "title": c.get("title", ""),
                    "grade": c.get("grade_label", ""),
                    "track": c.get("track_label", ""),
                    "book_code": c.get("book_code", ""),
                }
                for c in items
            ],
            "grade": first.get("grade_label", ""),
            "track": first.get("track_label", ""),
        })
    if subject is not None:
        normalized["subject"] = getattr(subject, "subject_id", "")
        normalized["subject_label"] = getattr(subject, "label", "")
    if forced_stop:
        normalized["limitations"] += " آزمون پیش از تکمیل مسیر معمول متوقف شد؛ اطمینان نتیجه محدود است."
    return normalized


def build_improvement(report: dict, subject, courses: list[dict]) -> dict:
    """Run the Learning Improvement Engine over a finished report.

    The diagnostic brain is untouched: this is a second, separate call whose
    only input is the report plus the subject's curriculum graph.  When the
    report has no confirmed finding there is nothing to optimise, so we answer
    deterministically instead of spending a model call on an invented weakness.
    """
    if not improvement_engine.has_findings(report):
        return improvement_engine.no_findings_plan(report)
    system_prompt, user_message = improvement_engine.build_request(subject, report, courses)
    result, _model = call_model(
        [{"role": "user", "content": user_message}],
        json_mode=True,
        task="improvement_plan",
        system_prompt=system_prompt,
    )
    return improvement_engine.normalize(result, report)


def secure_cookie_suffix() -> str:
    """``; Secure`` when the app is served over HTTPS.

    Render (and most hosts) terminate TLS in front of the container, so the
    cookie must be marked Secure there. Kept opt-in so a plain-HTTP local run
    still works. Set SDDESK_SECURE_COOKIES=1 on the host.
    """
    flag = (os.getenv("SDDESK_SECURE_COOKIES") or "").strip().lower()
    return "; Secure" if flag in {"1", "true", "yes", "on"} else ""


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def user_for_token(token: str):
    if not token:
        return None
    with db_conn() as con:
        row = con.execute("SELECT u.id,u.email,u.display_name,u.role,u.active,u.grade,u.track FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?", (token_digest(token), utcnow())).fetchone()
    return dict(row) if row and row["active"] else None


def _profile_needed(user) -> bool:
    """True when a non-admin account still has no valid grade/track saved.

    Admins are VIP: they never need a grade/track and can open every book.
    Students must choose a grade and track (at registration, or in the
    in-app completion form) before they can use the diagnostics.
    """
    if not user:
        return False
    # Callers pass either a dict (session user) or a sqlite3.Row (login query);
    # Rows have no .get(), so read through a tiny accessor that handles both.
    def _field(key, default=None):
        try:
            return user[key]
        except Exception:
            return default

    if _field("role") == "admin":
        return False
    return not valid_grade_track(_field("grade"), _field("track"))


class Handler(BaseHTTPRequestHandler):
    server_version = "ELIO/2.0.0-RootCause"

    def log_message(self, fmt, *args):
        logging.info("%s - %s", self.address_string(), fmt % args)

    def send_data(self, status_code: int, body: bytes, content_type: str):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            logging.info("Client disconnected before response completed")

    def send_json(self, status_code: int, payload, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError): pass

    def get_user(self):
        cookie = http.cookies.SimpleCookie()
        try: cookie.load(self.headers.get("Cookie", ""))
        except Exception: return None
        morsel = cookie.get("sddesk_session")
        return user_for_token(morsel.value) if morsel else None

    def require_user(self):
        self.current_user = self.get_user()
        if not self.current_user:
            self.send_error_json(401, "برای ادامه ابتدا وارد حساب کاربری شو.")
            return False
        return True

    def require_admin(self):
        if not self.require_user(): return False
        if self.current_user.get("role") != "admin":
            self.send_error_json(403, "این بخش فقط برای مدیر سیستم در دسترس است.")
            return False
        return True

    def send_error_json(self, status_code: int, message: str):
        self.send_json(status_code, {"error": message})

    def do_GET(self):
        path = unquote(self.path.split("?", 1)[0])
        try:
            if path == "/":
                # Public landing page — no authentication required.
                return self.send_data(200, (ROOT / "templates" / "landing.html").read_bytes(), "text/html; charset=utf-8")
            if path in {"/app", "/app/"}:
                return self.send_data(200, (ROOT / "templates" / "index.html").read_bytes(), "text/html; charset=utf-8")
            if path in {"/register", "/register/"}:
                return self.send_data(200, (ROOT / "templates" / "register.html").read_bytes(), "text/html; charset=utf-8")
            if path.startswith("/static/"):
                name = path.removeprefix("/static/")
                if name not in {"style.css", "app.js", "landing.css"}:
                    return self.send_error_json(404, "فایل پیدا نشد.")
                file_path = ROOT / "static" / name
                ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
                return self.send_data(200, file_path.read_bytes(), f"{ctype}; charset=utf-8")
            if path == "/api/auth/me":
                user = self.get_user()
                if user:
                    user["profile_needed"] = _profile_needed(user)
                return self.send_json(200, {"authenticated": bool(user), "user": user})
            if path == "/api/auth/options":
                # Public, read-only: grade/track choices for the registration
                # form and the in-app completion form. Same taxonomy the book
                # registries use — no separate names are invented here.
                return self.send_json(200, subject_common.registration_options())
            if path == "/api/health":
                load_dotenv(ENV_FILE, override=True)
                return self.send_json(200, {"app": "ELIO", **provider_status(), **catalog_stats(), "academic_year": "1405-1406"})
            if path == "/api/subjects":
                # The desktop menu is built from this list, so adding a subject
                # package is enough to make it appear in the interface.
                return self.send_json(200, {
                    "subjects": subject_catalog.list_subjects(),
                    "default": subject_catalog.DEFAULT_SUBJECT,
                    "max_books": subject_common.MAX_BOOKS_PER_DIAGNOSTIC,
                })
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/courses", path)
            if match:
                if not self.require_user(): return
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                if self.current_user.get("role") == "admin":
                    return self.send_json(200, {
                        "subject": subject.meta,
                        "scope": "all_books",
                        "grade_label": "همهٔ پایه‌ها",
                        "track_label": "همهٔ رشته‌ها",
                        "max_books": subject_common.MAX_BOOKS_PER_DIAGNOSTIC,
                        "courses": [subject_common.public_course(c, subject.registry) for c in subject.registry.all_books()],
                    })
                grade, track = self.current_user.get("grade", ""), self.current_user.get("track", "")
                return self.send_json(200, {"subject": subject.meta, "scope": "assigned_path", "grade": grade, "grade_label": GRADE_LABELS.get(grade, "تعیین‌نشده"), "track": track, "track_label": TRACK_LABELS.get(track, "تعیین‌نشده"), "max_books": subject_common.MAX_BOOKS_PER_DIAGNOSTIC, "courses": [subject_common.public_course(c, subject.registry) for c in subject.registry.eligible_books(grade, track)]})
            if path == "/api/settings":
                if not self.require_admin(): return
                load_dotenv(ENV_FILE, override=True)
                return self.send_json(200, {
                    **provider_status(),
                    "openrouter_api_key_configured": configured_provider("openrouter"),
                    "deepseek_api_key_configured": configured_provider("deepseek"),
                    "openrouter_model": current_model("openrouter"),
                    "deepseek_model": current_model("deepseek"),
                    "openrouter_model_is_default": not bool(os.getenv("OPENROUTER_MODEL", "").strip()),
                    "deepseek_model_is_default": not bool(os.getenv("DEEPSEEK_MODEL", "").strip()),
                })
            if path == "/api/tasks":
                if not self.require_user(): return
                with db_conn() as con:
                    rows = con.execute("SELECT * FROM tasks WHERE user_id=? ORDER BY done ASC, CASE WHEN due_date='' THEN 1 ELSE 0 END, due_date ASC, created_at DESC", (self.current_user["id"],)).fetchall()
                return self.send_json(200, [dict(row) for row in rows])
            if path == "/api/schedule":
                if not self.require_user(): return
                with db_conn() as con:
                    rows = con.execute("SELECT * FROM schedule_items WHERE user_id=? ORDER BY CASE day WHEN 'sat' THEN 1 WHEN 'sun' THEN 2 WHEN 'mon' THEN 3 WHEN 'tue' THEN 4 WHEN 'wed' THEN 5 WHEN 'thu' THEN 6 ELSE 7 END, start_time", (self.current_user["id"],)).fetchall()
                return self.send_json(200, [dict(row) for row in rows])
            if path == "/api/admin/diagnostics":
                if not self.require_admin(): return
                with db_conn() as con:
                    rows = con.execute(
                        """
                        SELECT d.id,d.subject_id,d.grade,d.track,d.course_ids,d.status,
                               d.turns,d.created_at,d.updated_at,
                               u.display_name AS student_name,u.email AS student_email
                        FROM math_diagnostics AS d
                        LEFT JOIN users AS u ON u.id=d.user_id
                        ORDER BY d.created_at DESC
                        LIMIT 100
                        """
                    ).fetchall()
                return self.send_json(200, [dict(row) for row in rows])
            admin_history_match = re.fullmatch(r"/api/admin/diagnostics/([a-f0-9-]+)/history", path, re.I)
            if admin_history_match:
                if not self.require_admin(): return
                diagnostic_id = admin_history_match.group(1)
                with db_conn() as con:
                    row = con.execute(
                        """
                        SELECT d.id,d.user_id,d.subject_id,d.grade,d.track,d.course_ids,
                               d.status,d.turns,d.created_at,d.updated_at,
                               u.display_name AS student_name,u.email AS student_email
                        FROM math_diagnostics AS d
                        LEFT JOIN users AS u ON u.id=d.user_id
                        WHERE d.id=?
                        """,
                        (diagnostic_id,),
                    ).fetchone()
                    if not row:
                        return self.send_error_json(404, "آزمون پیدا نشد.")
                    events = learning_memory.list_events(
                        con, diagnostic_id=diagnostic_id, user_id=row["user_id"]
                    )
                return self.send_json(200, {
                    "diagnostic_id": row["id"],
                    "subject_id": row["subject_id"],
                    "grade": row["grade"],
                    "track": row["track"],
                    "course_ids": row["course_ids"],
                    "status": row["status"],
                    "answered_turns": row["turns"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "student_name": row["student_name"] or "کاربر حذف‌شده",
                    "student_email": row["student_email"] or "",
                    "events": events,
                })
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostics", path)
            if match:
                if not self.require_user(): return
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                with db_conn() as con:
                    rows = con.execute("SELECT id,grade,track,course_id,course_ids,status,turns,created_at,updated_at FROM math_diagnostics WHERE user_id=? AND subject_id=? ORDER BY created_at DESC LIMIT 20", (self.current_user["id"], subject.subject_id)).fetchall()
                return self.send_json(200, [dict(row) for row in rows])
            history_match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostic/([a-f0-9-]+)/history", path, re.I)
            if history_match:
                if not self.require_user(): return
                subject = subject_or_404(history_match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                sid = history_match.group(2)
                with db_conn() as con:
                    row = con.execute(
                        "SELECT id,status,turns,created_at,updated_at FROM math_diagnostics WHERE id=? AND user_id=? AND subject_id=?",
                        (sid, self.current_user["id"], subject.subject_id),
                    ).fetchone()
                    if not row:
                        return self.send_error_json(404, "آزمون پیدا نشد.")
                    events = learning_memory.list_events(
                        con, diagnostic_id=sid, user_id=self.current_user["id"]
                    )
                return self.send_json(200, {
                    "diagnostic_id": row["id"], "status": row["status"],
                    "answered_turns": row["turns"], "created_at": row["created_at"],
                    "updated_at": row["updated_at"], "events": events,
                })
            if path == "/api/admin/users":
                if not self.require_admin(): return
                with db_conn() as con:
                    rows = con.execute("SELECT id,email,display_name,role,active,grade,track,created_at FROM users ORDER BY role DESC,created_at ASC").fetchall()
                return self.send_json(200, [dict(row) for row in rows])
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostic/([a-f0-9-]+)", path, re.I)
            if match:
                if not self.require_user(): return
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                sid = match.group(2)
                with db_conn() as con:
                    row = con.execute("SELECT * FROM math_diagnostics WHERE id=? AND user_id=? AND subject_id=?", (sid, self.current_user["id"], subject.subject_id)).fetchone()
                if not row:
                    return self.send_error_json(404, "آزمون پیدا نشد.")
                if row["status"] == "complete":
                    return self.send_json(200, {"status": "complete", "report": json.loads(row["report_json"] or "{}"), "answered_turns": row["turns"]})
                question_data = json.loads(row["question_json"] or "{}")
                if is_unusable_question(question_data.get("next_question")):
                    # Repair an already-saved bad question so an existing session
                    # can continue after the user updates the application.
                    messages = json.loads(row["messages_json"] or "[]")
                    courses = session_courses(row, subject)
                    messages.append({
                        "role": "user",
                        "content": (
                            "سؤال ذخیره‌شدهٔ فعلی ناقص است یا به یک داده/متن/شکلِ نمایش‌داده‌نشده ارجاع می‌دهد. "
                            "با توجه به سابقهٔ آزمون و کتاب‌های انتخاب‌شده، یک سؤال کامل و مستقل تولید کن؛ "
                            "تمام داده‌ها و متن‌های لازم را در خود next_question بیاور و از ارجاع مبهم پرهیز کن. فقط JSON معتبر برگردان."
                        ),
                    })
                    result, model = call_diagnostic_model(messages, task="diagnostic_resume_question_repair", system_prompt=subject.system_prompt)
                    messages.append({"role": "assistant", "content": json.dumps(result, ensure_ascii=False)})
                    if result.get("status") == "complete":
                        report = normalize_report(result, int(row["turns"]), courses=courses, subject=subject)
                        with db_conn() as con:
                            con.execute(
                                "UPDATE math_diagnostics SET status='complete',messages_json=?,state_json=?,report_json=?,updated_at=? WHERE id=? AND user_id=?",
                                (json.dumps(messages, ensure_ascii=False), json.dumps({"model": model, "answered": int(row["turns"])}, ensure_ascii=False), json.dumps(report, ensure_ascii=False), utcnow(), sid, self.current_user["id"]),
                            )
                            learning_memory.record_event(
                                con, diagnostic_id=sid, user_id=self.current_user["id"],
                                event_type="report", turn_index=int(row["turns"]),
                                payload={"report": report, "model": model, "legacy_repair": True},
                                created_at=utcnow(),
                            )
                        return self.send_json(200, {"status": "complete", "report": report, "answered_turns": row["turns"]})
                    question_data = {
                        "next_question": str(result.get("next_question") or "").strip(),
                        "answer_format": str(result.get("answer_format") or "پاسخت را همراه با مراحل حل بنویس."),
                        "neutral_message": str(result.get("neutral_message") or ""),
                    }
                    if not question_data["next_question"]:
                        raise ValueError("مدل برای ادامهٔ آزمون سؤال واقعی برنگرداند. دوباره تلاش کن یا سرویس دیگری را انتخاب کن.")
                    with db_conn() as con:
                        con.execute(
                            "UPDATE math_diagnostics SET messages_json=?,state_json=?,question_json=?,updated_at=? WHERE id=? AND user_id=?",
                            (json.dumps(messages, ensure_ascii=False), json.dumps({"model": model, "answered": int(row["turns"])}, ensure_ascii=False), json.dumps(question_data, ensure_ascii=False), utcnow(), sid, self.current_user["id"]),
                        )
                        learning_memory.record_event(
                            con, diagnostic_id=sid, user_id=self.current_user["id"],
                            event_type="question", turn_index=int(row["turns"]) + 1,
                            payload={
                                "question": question_data["next_question"],
                                "answer_format": question_data["answer_format"],
                                "neutral_message": question_data["neutral_message"],
                                "model": model,
                                "repaired": True,
                            },
                            created_at=utcnow(),
                        )
                    return self.send_json(200, {"status": "active", "session_id": sid, "answered_turns": row["turns"], **question_data, "model": model})
                return self.send_json(200, {"status": "active", "session_id": sid, "answered_turns": row["turns"], **question_data})
            return self.send_error_json(404, "مسیر درخواستی پیدا نشد.")
        except Exception as exc:
            logging.exception("GET request failed: %s", path)
            return self.send_error_json(500, "خطای داخلی سرور رخ داد؛ چند لحظهٔ دیگر دوباره تلاش کنید.")

    def do_POST(self):
        path = unquote(self.path.split("?", 1)[0])
        try:
            data = read_json_body(self)
            if path == "/api/auth/login":
                email = str(data.get("email") or "").strip().lower()
                password = str(data.get("password") or "")
                with db_conn() as con:
                    row = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
                if not row or not row["active"] or not password_matches(password, row["password_hash"]):
                    return self.send_error_json(401, "ایمیل یا گذرواژه درست نیست.")
                token = secrets.token_urlsafe(36)
                expires = (datetime.now(timezone.utc) + __import__('datetime').timedelta(days=7)).isoformat(timespec="seconds")
                with db_conn() as con:
                    con.execute("INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)", (token_digest(token), row["id"], expires, utcnow()))
                user = {"id": row["id"], "email": row["email"], "display_name": row["display_name"], "role": row["role"], "grade": row["grade"], "track": row["track"], "profile_needed": _profile_needed(row)}
                return self.send_json(200, {"ok": True, "user": user}, {"Set-Cookie": f"sddesk_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800{secure_cookie_suffix()}"})
            if path == "/api/auth/profile":
                if not self.require_user(): return
                # A student may set or change ONLY their own grade/track.
                # The UPDATE is scoped by the session user id — there is no
                # way to touch another account through this endpoint, and any
                # extra ids in the payload are ignored. Admins skip this
                # entirely (they have no grade/track); the admin panel keeps
                # precedence and can override any student at any time.
                if self.current_user.get("role") == "admin":
                    return self.send_error_json(400, "حساب مدیر نیازی به تعیین پایه و رشته ندارد.")
                grade = str(data.get("grade") or "").strip()
                track = str(data.get("track") or "").strip()
                if not grade or not track:
                    return self.send_error_json(400, "پایه و رشتهٔ تحصیلی را انتخاب کن.")
                if not valid_grade_track(grade, track):
                    return self.send_error_json(400, "پایه یا رشتهٔ انتخاب‌شده معتبر نیست. ترکیب پایه و رشته را دوباره بررسی کن.")
                with db_conn() as con:
                    con.execute("UPDATE users SET grade=?,track=? WHERE id=? AND role='student'", (grade, track, self.current_user["id"]))
                self.current_user["grade"], self.current_user["track"] = grade, track
                return self.send_json(200, {"ok": True, "grade": grade, "track": track})
            if path == "/api/auth/logout":
                cookie = http.cookies.SimpleCookie()
                try: cookie.load(self.headers.get("Cookie", ""))
                except Exception: pass
                morsel = cookie.get("sddesk_session")
                if morsel:
                    with db_conn() as con: con.execute("DELETE FROM sessions WHERE token_hash=?", (token_digest(morsel.value),))
                return self.send_json(200, {"ok": True}, {"Set-Cookie": f"sddesk_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0{secure_cookie_suffix()}"})
            if path == "/api/auth/register":
                email = str(data.get("email") or "").strip().lower()
                password = str(data.get("password") or "")
                display_name = str(data.get("display_name") or "").strip()[:80] or email.split("@", 1)[0][:80]
                if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
                    return self.send_error_json(400, "نشانی ایمیل معتبر نیست.")
                if len(password) < 8:
                    return self.send_error_json(400, "گذرواژه باید حداقل ۸ نویسه داشته باشد.")
                # Grade and track are required at registration: the student
                # chooses them, and they are saved on the account so they
                # persist across logins with no admin involvement.
                grade = str(data.get("grade") or "").strip()
                track = str(data.get("track") or "").strip()
                if not grade or not track:
                    return self.send_error_json(400, "پایه و رشتهٔ تحصیلی را انتخاب کن.")
                if not valid_grade_track(grade, track):
                    return self.send_error_json(400, "پایه یا رشتهٔ انتخاب‌شده معتبر نیست. ترکیب پایه و رشته را دوباره بررسی کن.")
                ident = str(uuid.uuid4())
                try:
                    with db_conn() as con:
                        con.execute("INSERT INTO users(id,email,display_name,password_hash,role,active,grade,track,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                                    (ident, email, display_name, password_hash(password), "student", 1, grade, track, utcnow()))
                except sqlite3.IntegrityError:
                    return self.send_error_json(409, "این ایمیل قبلاً ثبت شده است.")
                token = secrets.token_urlsafe(36)
                expires = (datetime.now(timezone.utc) + __import__('datetime').timedelta(days=7)).isoformat(timespec="seconds")
                with db_conn() as con:
                    con.execute("INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)", (token_digest(token), ident, expires, utcnow()))
                user = {"id": ident, "email": email, "display_name": display_name, "role": "student", "grade": grade, "track": track, "profile_needed": False}
                return self.send_json(201, {"ok": True, "user": user}, {"Set-Cookie": f"sddesk_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800{secure_cookie_suffix()}"})
            if path == "/api/admin/users":
                if not self.require_admin(): return
                email = str(data.get("email") or "").strip().lower()
                name = str(data.get("display_name") or "کاربر جدید").strip()[:80]
                password = str(data.get("password") or "")
                grade, track = str(data.get("grade") or ""), str(data.get("track") or "")
                if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
                    return self.send_error_json(400, "نشانی ایمیل معتبر نیست.")
                if len(password) < 8: return self.send_error_json(400, "گذرواژه باید حداقل ۸ نویسه داشته باشد.")
                if grade not in GRADE_LABELS or track not in TRACK_LABELS:
                    return self.send_error_json(400, "پایه و رشتهٔ دانش‌آموز را مشخص کن.")
                ident = str(uuid.uuid4())
                try:
                    with db_conn() as con:
                        con.execute("INSERT INTO users(id,email,display_name,password_hash,role,active,grade,track,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (ident,email,name,password_hash(password),"student",1,grade,track,utcnow()))
                except sqlite3.IntegrityError:
                    return self.send_error_json(409, "این ایمیل قبلاً ثبت شده است.")
                return self.send_json(201, {"id":ident,"email":email,"display_name":name,"role":"student","active":1,"grade":grade,"track":track})
            if path != "/api/settings" and not self.require_user(): return
            if path == "/api/settings":
                if not self.require_admin(): return
                # Legacy fields are accepted for compatibility with older admin clients.
                openrouter_key = str(data.get("openrouter_api_key", data.get("api_key", "")) or "").strip()
                deepseek_key = str(data.get("deepseek_api_key") or "").strip()
                openrouter_model = str(data.get("openrouter_model", data.get("model", "")) or "").strip()
                deepseek_model = str(data.get("deepseek_model", "") or "").strip()
                primary = str(data.get("primary_provider") or "openrouter").strip().lower()
                clear_openrouter = bool(data.get("clear_openrouter_key"))
                clear_deepseek = bool(data.get("clear_deepseek_key"))
                if primary not in PROVIDERS:
                    return self.send_error_json(400, "ارائه‌دهندهٔ اصلی معتبر نیست.")
                for key in (openrouter_key, deepseek_key):
                    if "\n" in key or "\r" in key:
                        return self.send_error_json(400, "کلید واردشده معتبر نیست.")
                for model_value in (openrouter_model, deepseek_model):
                    if len(model_value) > 180 or any(char.isspace() for char in model_value):
                        return self.send_error_json(400, "شناسهٔ مدل باید بدون فاصله و حداکثر ۱۸۰ نویسه باشد.")
                save_env_config(
                    openrouter_api_key=openrouter_key or None,
                    deepseek_api_key=deepseek_key or None,
                    openrouter_model=openrouter_model,
                    deepseek_model=deepseek_model,
                    primary=primary,
                    clear_openrouter_key=clear_openrouter,
                    clear_deepseek_key=clear_deepseek,
                )
                return self.send_json(200, {
                    "ok": True, **provider_status(),
                    "openrouter_api_key_configured": configured_provider("openrouter"),
                    "deepseek_api_key_configured": configured_provider("deepseek"),
                })
            if path == "/api/test":
                if not self.require_admin(): return
                answer, model = call_model([{"role": "user", "content": "فقط یک واژهٔ فارسی برای آزمایش اتصال بنویس: سلام"}], json_mode=False, task="connection_test")
                provider_label = PROVIDERS[active_provider()]["label"]
                return self.send_json(200, {"ok": True, "message": f"اتصال به {provider_label} موفق بود.", "provider": provider_label, "model": model, "response": answer[:120]})
            if path == "/api/tasks":
                if not self.require_user(): return
                title = str(data.get("title") or "").strip()[:240]
                if not title:
                    return self.send_error_json(400, "عنوان وظیفه را وارد کن.")
                due = str(data.get("due_date") or "")[:10]
                if due and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due):
                    return self.send_error_json(400, "تاریخ موعد معتبر نیست.")
                priority = data.get("priority") if data.get("priority") in ("low", "normal", "high") else "normal"
                ident, now = str(uuid.uuid4()), utcnow()
                with db_conn() as con:
                    con.execute("INSERT INTO tasks(id,title,due_date,priority,created_at,updated_at,user_id) VALUES(?,?,?,?,?,?,?)", (ident, title, due, priority, now, now, self.current_user["id"]))
                return self.send_json(201, {"id": ident, "title": title, "due_date": due, "priority": priority, "done": 0})
            if path == "/api/schedule":
                if not self.require_user(): return
                day, title = str(data.get("day") or ""), str(data.get("title") or "").strip()[:200]
                if day not in DAY_LABELS or not title:
                    return self.send_error_json(400, "روز و عنوان فعالیت را مشخص کن.")
                start, end = str(data.get("start_time") or "")[:5], str(data.get("end_time") or "")[:5]
                ident = str(uuid.uuid4())
                with db_conn() as con:
                    con.execute("INSERT INTO schedule_items(id,day,title,start_time,end_time,location,notes,created_at,user_id) VALUES(?,?,?,?,?,?,?,?,?)", (ident, day, title, start, end, str(data.get("location") or "")[:120], str(data.get("notes") or "")[:500], utcnow(), self.current_user["id"]))
                return self.send_json(201, {"id": ident, "day": day, "title": title, "start_time": start, "end_time": end})
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostic/start", path)
            if match:
                if not self.require_user(): return
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                role = self.current_user.get("role")
                if role not in ("student", "admin"):
                    return self.send_error_json(403, "دسترسی به موتور عیب‌یاب مجاز نیست.")
                # Multi-book first; the single-book key stays supported so older
                # clients and saved flows keep working.
                raw_ids = data.get("course_ids")
                if raw_ids in (None, "", [], ()):
                    raw_ids = data.get("course_id")
                is_admin = role == "admin"
                grade, track = "", ""
                if not is_admin:
                    grade, track = self.current_user.get("grade", ""), self.current_user.get("track", "")
                    if grade not in GRADE_LABELS or track not in TRACK_LABELS:
                        raise ValueError("برای ساخت آزمون، ابتدا پایه و رشتهٔ تحصیلی‌ات را در پرونده‌ات کامل کن.")
                courses, selection_error = subject_common.resolve_courses(
                    subject.registry, raw_ids, grade, track,
                    is_admin=is_admin, catalog_label=subject.catalog_label,
                )
                if selection_error:
                    raise ValueError(selection_error)
                if is_admin:
                    # Admin diagnostics are an evaluation/preview workflow: the
                    # books themselves define the grade/track of the session.
                    grade, track = courses[0]["grade"], courses[0]["track"]
                excluded = str(data.get("excluded_topics") or "").strip()[:500]
                if not any(configured_provider(name) for name in PROVIDERS):
                    raise RuntimeError("کلید API ثبت نشده است. مدیر باید در تنظیمات یکی از کلیدهای OpenRouter یا DeepSeek را وارد کند.")
                messages = [{"role": "user", "content": build_start_message(courses, excluded, subject)}]
                result, model = call_diagnostic_model(messages, task="diagnostic_start", system_prompt=subject.system_prompt)
                if result.get("status") == "complete":
                    raise ValueError("مدل پیش از دریافت پاسخ، آزمون را تمام کرد؛ دوباره تلاش کن یا مدل دیگری انتخاب کن.")
                question_data = {
                    "next_question": str(result.get("next_question") or "").strip(),
                    "answer_format": str(result.get("answer_format") or subject.meta.get("answer_format_hint") or "پاسخت را همراه با مراحل استدلال بنویس."),
                    "neutral_message": str(result.get("neutral_message") or ""),
                }
                if not question_data["next_question"]:
                    raise ValueError("مدل سؤال آغازین معتبر برنگرداند. دوباره تلاش کن یا مدل دیگری انتخاب کن.")
                assistant_msg = {"status": "in_progress", **question_data, "answered_turns": 0}
                messages.append({"role": "assistant", "content": json.dumps(assistant_msg, ensure_ascii=False)})
                sid, now = str(uuid.uuid4()), utcnow()
                course_ids = [course["course_id"] for course in courses]
                state = {"model": model, "answered": 0, "course_id": course_ids[0], "course_ids": course_ids, "subject_id": subject.subject_id}
                with db_conn() as con:
                    con.execute(
                        "INSERT INTO math_diagnostics(id,grade,track,course_id,course_ids,subject_id,excluded_topics,status,turns,messages_json,state_json,question_json,report_json,created_at,updated_at,user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (sid, grade, track, course_ids[0], ",".join(course_ids), subject.subject_id, excluded, "active", 0, json.dumps(messages, ensure_ascii=False), json.dumps(state, ensure_ascii=False), json.dumps(question_data, ensure_ascii=False), json.dumps({}, ensure_ascii=False), now, now, self.current_user["id"]),
                    )
                    learning_memory.record_event(
                        con, diagnostic_id=sid, user_id=self.current_user["id"],
                        event_type="question", turn_index=1,
                        payload={
                            "question": question_data["next_question"],
                            "answer_format": question_data["answer_format"],
                            "neutral_message": question_data["neutral_message"],
                            "model": model,
                        },
                        created_at=now,
                    )
                return self.send_json(200, {**assistant_msg, "session_id": sid, "model": model, "subject": subject.meta, "course": courses[0], "courses": courses})
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostic/([a-f0-9-]+)/answer", path, re.I)
            if match:
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                sid = match.group(2)
                submitted_answer = str(data.get("answer") or "")[:12000]
                answer = submitted_answer.strip()
                if set(data) - {"answer"}:
                    return self.send_error_json(400, "در این نسخه فقط پاسخ متنی پذیرفته می‌شود.")
                if not answer:
                    return self.send_error_json(400, "پاسخت را بنویس.")
                with db_conn() as con:
                    row = con.execute("SELECT * FROM math_diagnostics WHERE id=? AND user_id=? AND subject_id=?", (sid, self.current_user["id"], subject.subject_id)).fetchone()
                if not row or row["status"] != "active":
                    return self.send_error_json(404, "آزمون فعالی پیدا نشد. یک آزمون تازه شروع کن.")
                courses = session_courses(row, subject)
                # Optimistic lock: another request for this session may have
                # advanced it while we were reading. The UPDATE below is
                # guarded on the observed turns value; if it does not apply,
                # the answer is rejected instead of silently overwriting.
                expected_turns = int(row["turns"])
                new_turn = expected_turns + 1
                messages = json.loads(row["messages_json"])
                remaining = max(0, MAX_ANSWERS - new_turn)
                user_content = f"پاسخ دانش‌آموز (نوبت {new_turn} از حداکثر {MAX_ANSWERS}؛ {remaining} پاسخ دیگر باقی است):\n{answer}"
                messages.append({"role": "user", "content": user_content})
                result, model = call_diagnostic_model(
                    messages, task=f"diagnostic_turn_{new_turn}",
                    system_prompt=subject.system_prompt,
                )
                messages.append({"role": "assistant", "content": json.dumps(result, ensure_ascii=False)})
                if result.get("status") == "complete":
                    report = normalize_report(result, new_turn, courses=courses, subject=subject)
                    with db_conn() as con:
                        cur = con.execute("UPDATE math_diagnostics SET status='complete',turns=?,messages_json=?,state_json=?,report_json=?,updated_at=? WHERE id=? AND user_id=? AND turns=?", (new_turn, json.dumps(messages, ensure_ascii=False), json.dumps(session_state(row, model, new_turn, subject), ensure_ascii=False), json.dumps(report, ensure_ascii=False), utcnow(), sid, self.current_user["id"], expected_turns))
                        if cur.rowcount != 1:
                            return self.send_error_json(409, "این آزمون همین حالا توسط یک درخواست دیگر به‌روز شده است؛ صفحه را تازه کن و دوباره تلاش کن.")
                        learning_memory.record_event(
                            con, diagnostic_id=sid, user_id=self.current_user["id"],
                            event_type="answer", turn_index=new_turn,
                            payload={"answer": submitted_answer},
                            created_at=utcnow(),
                        )
                        learning_memory.record_event(
                            con, diagnostic_id=sid, user_id=self.current_user["id"],
                            event_type="report", turn_index=new_turn,
                            payload={"report": report, "model": model, "forced_stop": False},
                            created_at=utcnow(),
                        )
                    return self.send_json(200, {"status": "complete", "answered_turns": new_turn, "report": report, "model": model})
                if new_turn >= MAX_ANSWERS:
                    messages.append({"role": "user", "content": "دانش‌آموز اکنون ۷ پاسخ داده است. طبق شرط توقف، آزمون را همین حالا تمام کن و گزارش نهایی را در قالب JSON تعریف‌شده و به‌صورت فشرده برگردان؛ سؤال دیگری نپرس."})
                    forced, forced_model = call_model(messages, json_mode=True, task="diagnostic_final", system_prompt=subject.system_prompt)
                    messages.append({"role": "assistant", "content": json.dumps(forced, ensure_ascii=False)})
                    report = normalize_report(forced, new_turn, courses=courses, subject=subject)
                    with db_conn() as con:
                        cur = con.execute("UPDATE math_diagnostics SET status='complete',turns=?,messages_json=?,state_json=?,report_json=?,updated_at=? WHERE id=? AND user_id=? AND turns=?", (new_turn, json.dumps(messages, ensure_ascii=False), json.dumps(session_state(row, forced_model, new_turn, subject), ensure_ascii=False), json.dumps(report, ensure_ascii=False), utcnow(), sid, self.current_user["id"], expected_turns))
                        if cur.rowcount != 1:
                            return self.send_error_json(409, "این آزمون همین حالا توسط یک درخواست دیگر به‌روز شده است؛ صفحه را تازه کن و دوباره تلاش کن.")
                        learning_memory.record_event(
                            con, diagnostic_id=sid, user_id=self.current_user["id"],
                            event_type="answer", turn_index=new_turn,
                            payload={"answer": submitted_answer},
                            created_at=utcnow(),
                        )
                        learning_memory.record_event(
                            con, diagnostic_id=sid, user_id=self.current_user["id"],
                            event_type="report", turn_index=new_turn,
                            payload={"report": report, "model": forced_model, "forced_stop": True},
                            created_at=utcnow(),
                        )
                    return self.send_json(200, {"status": "complete", "answered_turns": new_turn, "report": report, "model": forced_model})
                question_data = {
                    "next_question": str(result.get("next_question") or "").strip(),
                    "answer_format": str(result.get("answer_format") or subject.meta.get("answer_format_hint") or "پاسخت را همراه با مراحل استدلال بنویس."),
                    "neutral_message": str(result.get("neutral_message") or "پاسخت ثبت شد؛ سؤال بعدی آماده است."),
                }
                if not question_data["next_question"]:
                    raise ValueError("مدل سؤال بعدی را برنگرداند. پاسخ قبلی در نشست ذخیره نشده است؛ دوباره تلاش کن.")
                state = session_state(row, model, new_turn, subject)
                with db_conn() as con:
                    cur = con.execute("UPDATE math_diagnostics SET turns=?,messages_json=?,state_json=?,question_json=?,updated_at=? WHERE id=? AND user_id=? AND turns=?", (new_turn, json.dumps(messages, ensure_ascii=False), json.dumps(state, ensure_ascii=False), json.dumps(question_data, ensure_ascii=False), utcnow(), sid, self.current_user["id"], expected_turns))
                    if cur.rowcount != 1:
                        return self.send_error_json(409, "این آزمون همین حالا توسط یک درخواست دیگر به‌روز شده است؛ صفحه را تازه کن و دوباره تلاش کن.")
                    learning_memory.record_event(
                        con, diagnostic_id=sid, user_id=self.current_user["id"],
                        event_type="answer", turn_index=new_turn,
                        payload={"answer": submitted_answer},
                        created_at=utcnow(),
                    )
                    learning_memory.record_event(
                        con, diagnostic_id=sid, user_id=self.current_user["id"],
                        event_type="question", turn_index=new_turn + 1,
                        payload={
                            "question": question_data["next_question"],
                            "answer_format": question_data["answer_format"],
                            "neutral_message": question_data["neutral_message"],
                            "model": model,
                        },
                        created_at=utcnow(),
                    )
                return self.send_json(200, {"status": "in_progress", "answered_turns": new_turn, **question_data, "model": model})
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostic/([a-f0-9-]+)/stop", path, re.I)
            if match:
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                sid = match.group(2)
                with db_conn() as con:
                    row = con.execute("SELECT * FROM math_diagnostics WHERE id=? AND user_id=? AND subject_id=? AND status='active'", (sid, self.current_user["id"], subject.subject_id)).fetchone()
                if not row:
                    return self.send_error_json(404, "آزمون فعالی برای پایان دادن پیدا نشد.")
                courses = session_courses(row, subject)
                messages = json.loads(row["messages_json"])
                messages.append({"role": "user", "content": "دانش‌آموز درخواست پایان آزمون را دارد. لطفاً بر اساس شواهد موجود، گزارش تشخیص نهایی را به صورت JSON کامل و فشرده برگردان."})
                result, model = call_model(messages, json_mode=True, task="diagnostic_stop", system_prompt=subject.system_prompt)
                messages.append({"role": "assistant", "content": json.dumps(result, ensure_ascii=False)})
                report = normalize_report(result, int(row["turns"]), forced_stop=True, courses=courses, subject=subject)
                with db_conn() as con:
                    cur = con.execute(
                        "UPDATE math_diagnostics SET status='complete',messages_json=?,state_json=?,report_json=?,updated_at=? WHERE id=? AND user_id=? AND subject_id=? AND status='active' AND turns=?",
                        (json.dumps(messages, ensure_ascii=False), json.dumps(session_state(row, model, int(row["turns"]), subject), ensure_ascii=False), json.dumps(report, ensure_ascii=False), utcnow(), sid, self.current_user["id"], subject.subject_id, int(row["turns"])),
                    )
                    if cur.rowcount != 1:
                        return self.send_error_json(409, "این آزمون هم‌زمان توسط درخواست دیگری پایان یافته است؛ صفحه را تازه کن.")
                    learning_memory.record_event(
                        con, diagnostic_id=sid, user_id=self.current_user["id"],
                        event_type="report", turn_index=int(row["turns"]),
                        payload={"report": report, "model": model, "forced_stop": True},
                        created_at=utcnow(),
                    )
                return self.send_json(200, {"status": "complete", "answered_turns": row["turns"], "report": report, "model": model})
            match = re.fullmatch(r"/api/([a-z][a-z_]*)/diagnostic/([a-f0-9-]+)/improvement", path, re.I)
            if match:
                if not self.require_user(): return
                subject = subject_or_404(match.group(1))
                if not subject:
                    return self.send_error_json(404, "این درس در برنامهٔ ELIO ثبت نشده است.")
                sid = match.group(2)
                with db_conn() as con:
                    row = con.execute("SELECT * FROM math_diagnostics WHERE id=? AND user_id=? AND subject_id=?", (sid, self.current_user["id"], subject.subject_id)).fetchone()
                if not row:
                    return self.send_error_json(404, "آزمون پیدا نشد.")
                if row["status"] != "complete":
                    return self.send_error_json(409, "این آزمون هنوز تمام نشده است؛ پس از پایان آزمون برنامهٔ تقویت ساخته می‌شود.")
                report = json.loads(row["report_json"] or "{}")
                # Cached: the plan is generated once per finished diagnostic, so
                # re-opening the report never bills the model twice. An empty
                # targets list is NOT cached: it usually means a transient empty
                # model reply, and pinning it would hide the plan forever.
                if isinstance(report.get("improvement"), dict) and report["improvement"].get("targets"):
                    return self.send_json(200, {"status": "complete", "improvement": report["improvement"], "report": report})
                courses = session_courses(row, subject)
                improvement = build_improvement(report, subject, courses)
                report["improvement"] = improvement
                with db_conn() as con:
                    con.execute(
                        "UPDATE math_diagnostics SET report_json=?,updated_at=? WHERE id=? AND user_id=?",
                        (json.dumps(report, ensure_ascii=False), utcnow(), sid, self.current_user["id"]),
                    )
                    learning_memory.record_event(
                        con, diagnostic_id=sid, user_id=self.current_user["id"],
                        event_type="improvement", turn_index=int(row["turns"]),
                        payload={"improvement": improvement},
                        created_at=utcnow(),
                    )
                return self.send_json(200, {"status": "complete", "improvement": improvement, "report": report})
            return self.send_error_json(404, "مسیر درخواستی پیدا نشد.")
        except ValueError as exc:
            return self.send_error_json(400, str(exc))
        except Exception as exc:
            # Details (paths, upstream bodies) stay in the server log; the
            # browser gets a generic message. RuntimeError texts are already
            # user-safe provider messages and are passed through for UX.
            logging.exception("POST request failed: %s", path)
            message = str(exc) if isinstance(exc, RuntimeError) else "خطای داخلی سرور رخ داد؛ چند لحظهٔ دیگر دوباره تلاش کنید."
            return self.send_error_json(502, message)

    def do_PATCH(self):
        if not self.require_user(): return
        path = unquote(self.path.split("?", 1)[0])
        try:
            data = read_json_body(self)
            admin_match = re.fullmatch(r"/api/admin/users/([a-f0-9-]+)", path, re.I)
            if admin_match:
                if not self.require_admin(): return
                uid = admin_match.group(1)
                with db_conn() as con:
                    target = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    if not target: return self.send_error_json(404, "کاربر پیدا نشد.")
                    if target["role"] == "admin": return self.send_error_json(400, "حساب مدیر اصلی از این بخش قابل تغییر نیست.")
                    # Validate EVERYTHING before mutating: db_conn commits on a
                    # normal return, so an early 400 after an UPDATE would still
                    # persist the partial change.
                    new_password = None
                    if data.get("password"):
                        new_password = str(data["password"])
                        if len(new_password) < 8:
                            return self.send_error_json(400, "گذرواژه باید حداقل ۸ نویسه داشته باشد.")
                    new_grade = new_track = None
                    if "grade" in data or "track" in data:
                        new_grade = str(data.get("grade", target["grade"]) or "")
                        new_track = str(data.get("track", target["track"]) or "")
                        if new_grade not in GRADE_LABELS or new_track not in TRACK_LABELS:
                            return self.send_error_json(400, "پایه و رشتهٔ معتبر انتخاب کن.")
                    if "active" in data:
                        con.execute("UPDATE users SET active=? WHERE id=?", (int(bool(data["active"])), uid))
                    if new_password:
                        con.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash(new_password), uid))
                        con.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
                    if new_grade is not None:
                        con.execute("UPDATE users SET grade=?,track=? WHERE id=?", (new_grade, new_track, uid))
                return self.send_json(200, {"ok": True})
            match = re.fullmatch(r"/api/tasks/([a-f0-9-]+)", path, re.I)
            if match:
                ident = match.group(1)
                with db_conn() as con:
                    row = con.execute("SELECT * FROM tasks WHERE id=? AND user_id=?", (ident, self.current_user["id"])).fetchone()
                    if not row:
                        return self.send_error_json(404, "وظیفه پیدا نشد.")
                    title = str(data.get("title", row["title"]) or "").strip()[:240]
                    if not title:
                        return self.send_error_json(400, "عنوان وظیفه نمی‌تواند خالی باشد.")
                    due = str(data.get("due_date", row["due_date"]) or "")[:10]
                    priority = data.get("priority", row["priority"])
                    if priority not in ("low", "normal", "high"):
                        priority = row["priority"]
                    done = int(bool(data.get("done", row["done"])))
                    con.execute("UPDATE tasks SET title=?,due_date=?,priority=?,done=?,updated_at=? WHERE id=? AND user_id=?", (title, due, priority, done, utcnow(), ident, self.current_user["id"]))
                return self.send_json(200, {"ok": True})
            match = re.fullmatch(r"/api/schedule/([a-f0-9-]+)", path, re.I)
            if match:
                ident = match.group(1)
                with db_conn() as con:
                    row = con.execute("SELECT * FROM schedule_items WHERE id=? AND user_id=?", (ident, self.current_user["id"])).fetchone()
                    if not row:
                        return self.send_error_json(404, "فعالیت پیدا نشد.")
                    day = str(data.get("day", row["day"]))
                    title = str(data.get("title", row["title"]) or "").strip()[:200]
                    if day not in DAY_LABELS or not title:
                        return self.send_error_json(400, "روز و عنوان فعالیت معتبر نیست.")
                    values = (day, title, str(data.get("start_time", row["start_time"]) or "")[:5], str(data.get("end_time", row["end_time"]) or "")[:5], str(data.get("location", row["location"]) or "")[:120], str(data.get("notes", row["notes"]) or "")[:500], ident)
                    con.execute("UPDATE schedule_items SET day=?,title=?,start_time=?,end_time=?,location=?,notes=? WHERE id=? AND user_id=?", values[:-1] + (ident, self.current_user["id"]))
                return self.send_json(200, {"ok": True})
            return self.send_error_json(404, "مسیر درخواستی پیدا نشد.")
        except Exception as exc:
            logging.exception("PATCH request failed: %s", path)
            return self.send_error_json(500, "خطای داخلی سرور رخ داد؛ چند لحظهٔ دیگر دوباره تلاش کنید.")

    def do_DELETE(self):
        if not self.require_user(): return
        path = unquote(self.path.split("?", 1)[0])
        try:
            match = re.fullmatch(r"/api/tasks/([a-f0-9-]+)", path, re.I)
            if match:
                with db_conn() as con:
                    con.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (match.group(1), self.current_user["id"]))
                return self.send_json(200, {"ok": True})
            match = re.fullmatch(r"/api/schedule/([a-f0-9-]+)", path, re.I)
            if match:
                with db_conn() as con:
                    con.execute("DELETE FROM schedule_items WHERE id=? AND user_id=?", (match.group(1), self.current_user["id"]))
                return self.send_json(200, {"ok": True})
            return self.send_error_json(404, "مسیر درخواستی پیدا نشد.")
        except Exception as exc:
            logging.exception("DELETE request failed: %s", path)
            return self.send_error_json(500, "خطای داخلی سرور رخ داد؛ چند لحظهٔ دیگر دوباره تلاش کنید.")


def main():
    # override=False so a platform-injected HOST/PORT/key is never replaced by
    # a stale .env that happens to ship alongside the code.
    load_dotenv(ENV_FILE, override=False)
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", PORT_DEFAULT))
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    print("ELIO — multi-subject root-cause diagnostic engine")
    print(f"URL: http://{host}:{port}")
    print(f"AI provider: {PROVIDERS[active_provider()]['label']} · model: {current_model()} · API key configured: {bool(provider_key(active_provider()))}")
    for item in subject_catalog.list_subjects():
        try:
            loaded = subject_catalog.load_subject(item["subject_id"])
            print(f"Assistant [{item['subject_id']}] {item['label']}: {len(loaded.registry.BOOKS)} textbooks")
        except Exception as exc:
            print(f"Assistant [{item['subject_id']}] FAILED TO LOAD: {exc}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nELIO stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
