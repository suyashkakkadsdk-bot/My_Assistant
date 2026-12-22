import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent / "jarvis_memory.db"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS facts (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )


def _now():
    return datetime.now(timezone.utc).isoformat()


def save_fact(key, value):
    init_db()
    key = key.strip().lower()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO facts (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (key, value, _now()),
        )


def get_all_facts():
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT key, value, updated_at FROM facts ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def search_facts(query):
    init_db()
    like = f"%{query.strip().lower()}%"
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT key, value, updated_at FROM facts
            WHERE lower(key) LIKE ? OR lower(value) LIKE ?
            ORDER BY updated_at DESC
            """,
            (like, like),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_fact(key):
    init_db()
    key = key.strip().lower()
    with _connect() as conn:
        cur = conn.execute("DELETE FROM facts WHERE key = ?", (key,))
    return cur.rowcount > 0


def add_note(content):
    init_db()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO notes (content, created_at, done) VALUES (?, ?, 0)",
            (content, _now()),
        )
    return cur.lastrowid


def list_notes(include_done=False):
    init_db()
    with _connect() as conn:
        if include_done:
            rows = conn.execute(
                "SELECT id, content, created_at, done FROM notes ORDER BY id DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, content, created_at, done FROM notes WHERE done = 0 ORDER BY id DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def complete_note(note_id):
    init_db()
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE notes SET done = 1 WHERE id = ? AND done = 0",
            (note_id,),
        )
    return cur.rowcount > 0


def save_message(role, content):
    if role not in ("user", "assistant"):
        raise ValueError("role must be 'user' or 'assistant'")
    init_db()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO chat_history (role, content, created_at) VALUES (?, ?, ?)",
            (role, content, _now()),
        )


def get_recent_messages(limit=10):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT role, content FROM chat_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def clear_chat_history():
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM chat_history")


def format_facts_for_prompt(max_chars=1500):
    facts = get_all_facts()
    if not facts:
        return ""
    lines = [f"- {f['key']}: {f['value']}" for f in facts]
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[: max_chars - 3].rstrip() + "..."
    return text


# Ensure tables exist on import
init_db()
