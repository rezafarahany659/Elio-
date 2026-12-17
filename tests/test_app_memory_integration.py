"""Black-box HTTP integration tests for the diagnostic memory workflow."""

from __future__ import annotations

import json
import os
import secrets
import tempfile
import threading
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

_TEST_ROOT = tempfile.TemporaryDirectory(prefix="elio-memory-integration-")
os.environ["SDDESK_DATA_DIR"] = os.path.join(_TEST_ROOT.name, "data")
os.environ["SDDESK_LOG_DIR"] = os.path.join(_TEST_ROOT.name, "logs")
os.environ["OPENROUTER_API_KEY"] = "ci-placeholder-not-a-real-key"

import app  # noqa: E402  (environment must be set before app initializes SQLite)


class DiagnosticMemoryHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        _TEST_ROOT.cleanup()

    def create_account(self, role="admin"):
        user_id = str(uuid.uuid4())
        email = f"memory-test-{user_id}@example.test"
        token = secrets.token_urlsafe(36)
        now = datetime.now(timezone.utc)
        with app.db_conn() as con:
            con.execute(
                """
                INSERT INTO users
                    (id,email,display_name,password_hash,role,active,grade,track,created_at)
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (
                    user_id, email, "Memory integration test",
                    app.password_hash(secrets.token_urlsafe(24)), role, 1,
                    "12" if role == "student" else "",
                    "humanities" if role == "student" else "",
                    now.isoformat(timespec="seconds"),
                ),
            )
            con.execute(
                "INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",
                (
                    app.token_digest(token),
                    user_id,
                    (now + timedelta(hours=1)).isoformat(timespec="seconds"),
                    now.isoformat(timespec="seconds"),
                ),
            )
        return user_id, token

    def request_json(self, path, token, payload=None, method=None):
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Cookie": f"sddesk_session={token}"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method or ("POST" if data is not None else "GET"),
        )
        try:
            with urlopen(request, timeout=8) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code < 500:
                raise
            body = error.read().decode("utf-8", errors="replace")
            log_path = app.LOG_DIR / "sddesk.log"
            log_tail = log_path.read_text(encoding="utf-8")[-8000:] if log_path.exists() else ""
            raise AssertionError(
                f"HTTP {error.code} for {path}: {body}\\nSERVER LOG:\\n{log_tail}"
            ) from error

    def test_start_answer_report_and_history_are_saved(self):
        owner_id, owner_token = self.create_account("admin")
        question_result = {
            "status": "in_progress",
            "next_question": "سؤال آزمایشی حافظه",
            "answer_format": "پاسخ تشریحی",
            "neutral_message": "شروع آزمون",
        }
        final_result = {
            "status": "complete",
            "report": {
                "summary": "گزارش آزمایشی",
                "findings": [],
                "covered_topics": ["مبحث آزمایشی"],
            },
        }

        with patch(
            "app.call_diagnostic_model",
            side_effect=[(question_result, "test-model"), (final_result, "test-model")],
        ):
            status, started = self.request_json(
                "/api/math/diagnostic/start",
                owner_token,
                {"course_id": "S01"},
            )
            self.assertEqual(status, 200)
            self.assertEqual(started["next_question"], question_result["next_question"])
            diagnostic_id = started["session_id"]

            submitted_answer = "  پاسخ دقیق دانش‌آموز  "
            status, completed = self.request_json(
                f"/api/math/diagnostic/{diagnostic_id}/answer",
                owner_token,
                {"answer": submitted_answer},
            )
            self.assertEqual(status, 200)
            self.assertEqual(completed["status"], "complete")

        with patch(
            "app.build_improvement",
            return_value={"targets": [{"skill": "نمونه", "steps": ["تمرین"]}]},
        ):
            status, improved = self.request_json(
                f"/api/math/diagnostic/{diagnostic_id}/improvement",
                owner_token,
                {},
            )
            self.assertEqual(status, 200)
            self.assertIn("targets", improved["improvement"])

        # Simulate a process restart: schema initialization must preserve the
        # event log and must not backfill duplicate events over new records.
        app.init_db()

        status, history = self.request_json(
            f"/api/math/diagnostic/{diagnostic_id}/history", owner_token
        )
        self.assertEqual(status, 200)
        self.assertEqual(history["diagnostic_id"], diagnostic_id)
        self.assertEqual(
            [event["event_type"] for event in history["events"]],
            ["question", "answer", "report", "improvement"],
        )
        question_event = next(
            event for event in history["events"] if event["event_type"] == "question"
        )
        answer_event = next(
            event for event in history["events"] if event["event_type"] == "answer"
        )
        report_event = next(
            event for event in history["events"] if event["event_type"] == "report"
        )
        self.assertEqual(question_event["payload"]["question"], question_result["next_question"])
        self.assertEqual(answer_event["payload"]["answer"], submitted_answer)
        self.assertEqual(report_event["payload"]["report"]["summary"], "گزارش آزمایشی")

        with app.db_conn() as con:
            saved_owner = con.execute(
                "SELECT user_id FROM math_diagnostics WHERE id=?", (diagnostic_id,)
            ).fetchone()
        self.assertEqual(saved_owner["user_id"], owner_id)

        _, other_token = self.create_account("student")
        with self.assertRaises(HTTPError) as error:
            self.request_json(
                f"/api/math/diagnostic/{diagnostic_id}/history", other_token
            )
        self.assertEqual(error.exception.code, 404)


    def test_admin_can_inspect_student_exam_history(self):
        student_id, student_token = self.create_account("student")
        _, admin_token = self.create_account("admin")
        question_result = {
            "status": "in_progress",
            "next_question": "سؤال خصوصی دانش‌آموز",
            "answer_format": "پاسخ تشریحی",
            "neutral_message": "شروع آزمون",
        }
        final_result = {
            "status": "complete",
            "report": {"summary": "گزارش دانش‌آموز", "findings": []},
        }
        with patch(
            "app.call_diagnostic_model",
            side_effect=[(question_result, "test-model"), (final_result, "test-model")],
        ):
            _, started = self.request_json(
                "/api/math/diagnostic/start", student_token, {"course_id": "S01"}
            )
            diagnostic_id = started["session_id"]
            _, completed = self.request_json(
                f"/api/math/diagnostic/{diagnostic_id}/answer",
                student_token,
                {"answer": "پاسخ دقیق برای مدیر"},
            )
        self.assertEqual(completed["status"], "complete")

        _, records = self.request_json("/api/admin/diagnostics", admin_token)
        record = next(item for item in records if item["id"] == diagnostic_id)
        self.assertEqual(record["student_name"], "Memory integration test")
        self.assertEqual(record["student_email"], f"memory-test-{student_id}@example.test")

        _, history = self.request_json(
            f"/api/admin/diagnostics/{diagnostic_id}/history", admin_token
        )
        self.assertEqual(history["student_name"], "Memory integration test")
        answer_event = next(event for event in history["events"] if event["event_type"] == "answer")
        report_event = next(event for event in history["events"] if event["event_type"] == "report")
        self.assertEqual(answer_event["payload"]["answer"], "پاسخ دقیق برای مدیر")
        self.assertEqual(report_event["payload"]["report"]["summary"], "گزارش دانش‌آموز")

        for path in (
            "/api/admin/diagnostics",
            f"/api/admin/diagnostics/{diagnostic_id}/history",
        ):
            with self.assertRaises(HTTPError) as error:
                self.request_json(path, student_token)
            self.assertEqual(error.exception.code, 403)

    def test_answer_endpoint_rejects_unexpected_fields_before_model_call(self):
        _, student_token = self.create_account("student")
        question_result = {
            "status": "in_progress",
            "next_question": "سؤال آزمون",
            "answer_format": "پاسخ متنی",
            "neutral_message": "",
        }
        with patch("app.call_diagnostic_model", return_value=(question_result, "test-model")):
            _, started = self.request_json(
                "/api/math/diagnostic/start", student_token, {"course_id": "S01"}
            )
        diagnostic_id = started["session_id"]
        with patch("app.call_diagnostic_model") as model_call:
            with self.assertRaises(HTTPError) as error:
                self.request_json(
                    f"/api/math/diagnostic/{diagnostic_id}/answer",
                    student_token,
                    {"answer": "پاسخ متنی", "extra_payload": "ignored"},
                )
            self.assertEqual(error.exception.code, 400)
            model_call.assert_not_called()

    def test_repeated_event_is_idempotent(self):
        from learning_memory import list_events, record_event

        with app.db_conn() as con:
            first = record_event(
                con,
                diagnostic_id="idempotent-exam",
                user_id="idempotent-user",
                event_type="question",
                turn_index=1,
                payload={"question": "نسخهٔ اول"},
                created_at=app.utcnow(),
            )
            second = record_event(
                con,
                diagnostic_id="idempotent-exam",
                user_id="idempotent-user",
                event_type="question",
                turn_index=1,
                payload={"question": "تلاش تکراری"},
                created_at=app.utcnow(),
            )
            events = list_events(
                con, diagnostic_id="idempotent-exam", user_id="idempotent-user"
            )
        self.assertEqual(first, second)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["payload"]["question"], "نسخهٔ اول")


if __name__ == "__main__":
    unittest.main()
