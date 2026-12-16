"""Append-only, user-scoped event history for diagnostic sessions."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from typing import Any

EVENT_TYPES = frozenset({"question", "answer", "report", "improvement"})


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

    cursor = con.execute(
        """
        INSERT INTO diagnostic_events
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
    return int(cursor.lastrowid)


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
