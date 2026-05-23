"""SQLite database initialization and helpers."""
import sqlite3
import os
import threading
from contextlib import contextmanager

from config import DB_PATH, DATA_DIR, DEFAULT_TEMPLATES

# Thread-local storage for connections (SQLite requires same-thread access)
_local = threading.local()


def get_db() -> sqlite3.Connection:
    """Get a thread-local database connection."""
    if not hasattr(_local, "conn") or _local.conn is None:
        os.makedirs(DATA_DIR, exist_ok=True)
        _local.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA foreign_keys=ON")
    return _local.conn


@contextmanager
def get_cursor():
    """Context manager that yields a cursor and commits on success."""
    db = get_db()
    cur = db.cursor()
    try:
        yield cur
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db():
    """Create tables and seed defaults. Called at app startup."""
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id              TEXT PRIMARY KEY,
            type            TEXT NOT NULL,
            status          TEXT NOT NULL DEFAULT 'pending',
            params_json     TEXT NOT NULL,
            result_json     TEXT,
            error_message   TEXT,
            account         TEXT,
            created_at      TEXT NOT NULL DEFAULT (datetime('now','localtime')),
            started_at      TEXT,
            completed_at    TEXT
        );

        CREATE TABLE IF NOT EXISTS task_logs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id     TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            level       TEXT NOT NULL DEFAULT 'info',
            message     TEXT NOT NULL,
            seq         INTEGER NOT NULL,
            created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        );
        CREATE INDEX IF NOT EXISTS idx_task_logs_task ON task_logs(task_id, seq);

        CREATE TABLE IF NOT EXISTS comment_history (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            feed_id         TEXT NOT NULL,
            feed_title      TEXT,
            feed_author     TEXT,
            comment_text    TEXT NOT NULL,
            account         TEXT NOT NULL,
            status          TEXT NOT NULL,
            error_message   TEXT,
            task_id         TEXT REFERENCES tasks(id),
            created_at      TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        );
        CREATE INDEX IF NOT EXISTS idx_comment_history_task ON comment_history(task_id);

        CREATE TABLE IF NOT EXISTS note_history (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            title           TEXT NOT NULL,
            content         TEXT NOT NULL,
            cover_path      TEXT,
            cover_style     TEXT,
            note_url        TEXT,
            status          TEXT NOT NULL,
            error_message   TEXT,
            task_id         TEXT REFERENCES tasks(id),
            created_at      TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS comment_templates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            text        TEXT NOT NULL,
            is_active   INTEGER NOT NULL DEFAULT 1,
            sort_order  INTEGER NOT NULL DEFAULT 0,
            created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime')),
            updated_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS settings (
            key         TEXT PRIMARY KEY,
            value       TEXT NOT NULL,
            updated_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        );
    """)
    db.commit()

    # Seed default settings if empty
    cur = db.execute("SELECT COUNT(*) FROM settings")
    if cur.fetchone()[0] == 0:
        defaults = {
            "default_max_comments": "40",
            "default_delay": "40",
            "default_max_age": "14",
            "default_port_a": "9222",
            "default_port_b": "9223",
            "no_exclude": "false",
        }
        for k, v in defaults.items():
            db.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (k, v))
        db.commit()

    # Seed default comment templates if empty
    cur = db.execute("SELECT COUNT(*) FROM comment_templates")
    if cur.fetchone()[0] == 0:
        for i, text in enumerate(DEFAULT_TEMPLATES):
            db.execute(
                "INSERT INTO comment_templates(text, is_active, sort_order) VALUES(?, 1, ?)",
                (text, i)
            )
        db.commit()
