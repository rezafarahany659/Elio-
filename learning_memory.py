"""Append-only, user-scoped event history for diagnostic sessions.

Legacy sessions are imported from their existing messages_json transcript once,
without changing or deleting the original diagnostic record.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Mapping
from typing import Any

EVENT_TYPES = frozenset({"question", "answer", "report", "improvement"})
ANSWER_PREFIX = re.compile(
    r"^پاسخ دانش‌آموز \(نوبت (\d+)[^)]*\):\n(.*)$",
    flags=re.DOTALL,
)
IMAGE_MARKER = "\n[دانش‌آموز یک تصویر چک‌نویس هم فرستاده است. محتوای تصویر ضمیمه را بررسی کن.]"


def ensure_schema(con: sqlite3.Connection) -> None:
    """Create the event log and indexes; safe to call on every application boot."""
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS diagnostic_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            diagnostic_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            event_type TEXT NOT NULL
                CHECK (event_type IN ('question', 'answer', 'report', 'improvement')),
            turn_index INTEGER NOT NULL CHECK (turn_index >= 0),
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_diagnostic_events_identity
            ON diagnostic_events(diagnostic_id, user_id, event_type, turn_index);
        CREATE INDEX IF NOT EXISTS idx_diagnostic_events_session
            ON diagnostic_events(user_id, diagnostic_id, id);
        CREATE INDEX IF NOT EXISTS idx_diagnostic_events_user_time
            ON diagnostic_events(user_id, created_at);
        """
    )


def record_event(
    con: sqlite3.Connection,
    *,
    diagnostic_id: str,
    user_id: str,
    event_type: str,
    turn_index: int,
    payload: Mapping[str, Any],
    created_at: str,
) -> int:
    """Append one immutable event inside the caller's current transaction."""
    if not diagnostic_id or not user_id:
        raise ValueError("diagnostic_id and user_id are required")
    if event_type not in EVENT_TYPES:
        raise ValueError(f"unsupported diagnostic event type: {event_type}")
    if isinstance(turn_index, bool) or not isinstance(turn_index, int) or turn_index < 0:
        raise ValueError("turn_index must be a non-negative integer")
    if not isinstance(payload, Mapping):
        raise ValueError("payload must be a mapping")
    if not created_at:
        raise ValueError("created_at is required")

    con.execute(
        """
        INSERT OR IGNORE INTO diagnostic_events
            (diagnostic_id, user_id, event_type, turn_index, payload_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            diagnostic_id,
            user_id,
            event_type,
            turn_index,
            json.dumps(dict(payload), ensure_ascii=False, separators=(",", ":")),
            created_at,
        ),
    )
    row = con.execute(
        """
        SELECT id FROM diagnostic_events
        WHERE diagnostic_id=? AND user_id=? AND event_type=? AND turn_index=?
        """,
        (diagnostic_id, user_id, event_type, turn_index),
    ).fetchone()
    if row is None:
        raise RuntimeError("event insert failed")
    return int(row[0])


def has_event(
    con: sqlite3.Connection,
    *,
    diagnostic_id: str,
    user_id: str,
    event_type: str,
    turn_index: int,
) -> bool:
    row = con.execute(
        """
        SELECT 1 FROM diagnostic_events
        WHERE diagnostic_id=? AND user_id=? AND event_type=? AND turn_index=?
        LIMIT 1
        """,
        (diagnostic_id, user_id, event_type, turn_index),
    ).fetchone()
    return row is not None


def backfill_legacy_sessions(con: sqlite3.Connection) -> int:
    """Import older diagnostics from messages_json once; keep original rows intact."""
    rows = con.execute(
        """
        SELECT d.id, d.user_id, d.status, d.turns, d.messages_json,
               d.report_json, d.state_json, d.updated_at
        FROM math_diagnostics AS d
        WHERE d.user_id <> ''
          AND NOT EXISTS (
              SELECT 1 FROM diagnostic_events AS e
              WHERE e.diagnostic_id=d.id AND e.user_id=d.user_id
          )
        ORDER BY d.created_at ASC
        """
    ).fetchall()
    imported = 0

    for row in rows:
        diagnostic_id, user_id = row[0], row[1]
        try:
            messages = json.loads(row[4] or "[]")
        except (TypeError, ValueError):
            messages = []
        if not isinstance(messages, list):
            messages = []

        event_time = str(row[7] or "")
        state = {}
        try:
            state = json.loads(row[6] or "{}")
        except (TypeError, ValueError):
            pass
        model = state.get("model") if isinstance(state, dict) else None

        for message_index, message in enumerate(messages):
            if not isinstance(message, dict):
                continue
            role = message.get("role")
            body = message.get("content", "")

            if role == "user" and isinstance(body, str):
                match = ANSWER_PREFIX.match(body)
                if match:
                    turn = int(match.group(1))
                    raw_answer = match.group(2)
                    image_attached = IMAGE_MARKER in raw_answer
                    answer = raw_answer.replace(IMAGE_MARKER, "")
                    if answer.endswith("\n") and image_attached:
                        answer = answer[:-1]
                    record_event(
                        con,
                        diagnostic_id=diagnostic_id,
                        user_id=user_id,
                        event_type="answer",
                        turn_index=turn,
                        payload={
                            "answer": answer,
                            "image_attached": image_attached,
                            "legacy_import": True,
                        },
                        created_at=event_time,
                    )
                    imported += 1
                continue

            if role == "assistant" and isinstance(body, str):
                try:
                    output = json.loads(body)
                except (TypeError, ValueError):
                    continue
                if not isinstance(output, dict):
                    continue
                question = str(output.get("next_question") or "").strip()
                if question:
                    # In a transcript, the number of submitted answers so far
                    # determines the question currently being shown.
                    answer_turns = [
                        int(m.group(1))
                        for prior in messages[:message_index]
                        if isinstance(prior, dict)
                        and prior.get("role") == "user"
                        and isinstance(prior.get("content"), str)
                        for m in [ANSWER_PREFIX.match(prior["content"])]
                        if m
                    ]
                    turn = max(answer_turns, default=0) + 1
                    if not has_event(
                        con, diagnostic_id=diagnostic_id, user_id=user_id,
                        event_type="question", turn_index=turn,
                    ):
                        record_event(
                            con,
                            diagnostic_id=diagnostic_id,
                            user_id=user_id,
                            event_type="question",
                            turn_index=turn,
                            payload={
                                "question": question,
                                "answer_format": output.get("answer_format", ""),
                                "request_scratchwork": bool(output.get("request_scratchwork")),
                                "neutral_message": output.get("neutral_message", ""),
                                "model": model,
                                "legacy_import": True,
                            },
                            created_at=event_time,
                        )
                        imported += 1

        if row[2] == "complete" and row[5]:
            try:
                report = json.loads(row[5])
            except (TypeError, ValueError):
                report = None
            if isinstance(report, dict) and report:
                record_event(
                    con,
                    diagnostic_id=diagnostic_id,
                    user_id=user_id,
                    event_type="report",
                    turn_index=int(row[3] or 0),
                    payload={"report": report, "model": model, "legacy_import": True},
                    created_at=event_time,
                )
                imported += 1

    return imported


def list_events(
    con: sqlite3.Connection,
    *,
    diagnostic_id: str,
    user_id: str,
) -> list[dict[str, Any]]:
    """Return events only for the exact owning user and diagnostic."""
    rows = con.execute(
        """
        SELECT id, event_type, turn_index, payload_json, created_at
        FROM diagnostic_events
        WHERE diagnostic_id=? AND user_id=?
        ORDER BY id ASC
        """,
        (diagnostic_id, user_id),
    ).fetchall()
    return [
        {
            "id": int(row[0]),
            "event_type": row[1],
            "turn_index": int(row[2]),
            "payload": json.loads(row[3]),
            "created_at": row[4],
        }
        for row in rows
    ]
