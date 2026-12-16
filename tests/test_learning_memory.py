import json
import sqlite3
import unittest

from learning_memory import ensure_schema, has_event, list_events, record_event


class LearningMemoryTests(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        ensure_schema(self.con)

    def tearDown(self):
        self.con.close()

    def test_schema_is_idempotent(self):
        ensure_schema(self.con)
        ensure_schema(self.con)
        names = {
            row[0]
            for row in self.con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        self.assertIn("diagnostic_events", names)

    def test_events_preserve_unicode_and_order(self):
        record_event(
            self.con,
            diagnostic_id="exam-1",
            user_id="student-1",
            event_type="question",
            turn_index=1,
            payload={"question": "حاصل عبارت ۲ + ۳ چیست؟"},
            created_at="2026-12-16T08:00:00+00:00",
        )
        record_event(
            self.con,
            diagnostic_id="exam-1",
            user_id="student-1",
            event_type="answer",
            turn_index=1,
            payload={"answer": " ۵ و دلیل آن جمع دو عدد است "},
            created_at="2026-12-16T08:00:30+00:00",
        )
        events = list_events(
            self.con, diagnostic_id="exam-1", user_id="student-1"
        )
        self.assertEqual([event["event_type"] for event in events], ["question", "answer"])
        self.assertEqual(events[0]["payload"]["question"], "حاصل عبارت ۲ + ۳ چیست؟")
        self.assertEqual(events[1]["payload"]["answer"], " ۵ و دلیل آن جمع دو عدد است ")

    def test_history_is_scoped_to_user(self):
        record_event(
            self.con,
            diagnostic_id="exam-1",
            user_id="student-1",
            event_type="report",
            turn_index=1,
            payload={"summary": "گزارش دانش‌آموز اول"},
            created_at="2026-12-16T08:00:00+00:00",
        )
        self.assertEqual(
            list_events(self.con, diagnostic_id="exam-1", user_id="student-2"),
            [],
        )

    def test_has_event(self):
        record_event(
            self.con,
            diagnostic_id="exam-1",
            user_id="student-1",
            event_type="question",
            turn_index=2,
            payload={"question": "سؤال دوم"},
            created_at="2026-12-16T08:00:00+00:00",
        )
        self.assertTrue(
            has_event(
                self.con,
                diagnostic_id="exam-1",
                user_id="student-1",
                event_type="question",
                turn_index=2,
            )
        )
        self.assertFalse(
            has_event(
                self.con,
                diagnostic_id="exam-1",
                user_id="student-1",
                event_type="question",
                turn_index=1,
            )
        )


    def test_legacy_transcript_backfills_once(self):
        from learning_memory import backfill_legacy_sessions

        self.con.execute(
            """
            CREATE TABLE math_diagnostics (
                id TEXT, user_id TEXT, status TEXT, turns INTEGER,
                messages_json TEXT, report_json TEXT, state_json TEXT,
                updated_at TEXT, created_at TEXT
            )
            """
        )
        transcript = [
            {"role": "user", "content": "آزمون را با کتاب انتخاب‌شده آغاز کن."},
            {"role": "assistant", "content": json.dumps({
                "status": "in_progress", "next_question": "سؤال اول",
                "answer_format": "پاسخ تشریحی"
            }, ensure_ascii=False)},
            {"role": "user", "content": "پاسخ دانش‌آموز (نوبت 1 از حداکثر 7؛ 6 پاسخ دیگر باقی است):\\nپاسخ من"},
            {"role": "assistant", "content": json.dumps({
                "next_question": "سؤال دوم", "answer_format": "کوتاه"
            }, ensure_ascii=False)},
        ]
        self.con.execute(
            "INSERT INTO math_diagnostics VALUES(?,?,?,?,?,?,?,?,?)",
            (
                "legacy-exam", "student-1", "complete", 1,
                json.dumps(transcript, ensure_ascii=False),
                json.dumps({"summary": "گزارش قدیمی"}, ensure_ascii=False),
                json.dumps({"model": "test-model"}),
                "2026-12-16T08:00:00+00:00",
                "2026-12-16T07:00:00+00:00",
            ),
        )

        imported = backfill_legacy_sessions(self.con)
        events = list_events(self.con, diagnostic_id="legacy-exam", user_id="student-1")
        self.assertEqual(imported, 4)
        self.assertEqual(
            [event["event_type"] for event in events],
            ["question", "answer", "question", "report"],
        )
        self.assertEqual(events[1]["payload"]["answer"], "پاسخ من")
        self.assertTrue(events[0]["payload"]["legacy_import"])
        self.assertEqual(backfill_legacy_sessions(self.con), 0)

    def test_invalid_event_is_rejected(self):
        with self.assertRaises(ValueError):
            record_event(
                self.con,
                diagnostic_id="exam-1",
                user_id="student-1",
                event_type="unknown",
                turn_index=1,
                payload={},
                created_at="2026-12-16T08:00:00+00:00",
            )
        with self.assertRaises(ValueError):
            record_event(
                self.con,
                diagnostic_id="exam-1",
                user_id="student-1",
                event_type="answer",
                turn_index=-1,
                payload={},
                created_at="2026-12-16T08:00:00+00:00",
            )


if __name__ == "__main__":
    unittest.main()
