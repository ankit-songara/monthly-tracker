"""SQLite storage for transactions."""

import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tracker.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS txns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    note TEXT,
    type TEXT NOT NULL,
    chat_id INTEGER,
    created_at TEXT NOT NULL
);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute(SCHEMA)
    conn.commit()
    conn.close()


def add(amount, category, note, type_, chat_id, date=None):
    date = date or datetime.now().strftime("%Y-%m-%d")
    created_at = datetime.now().isoformat(timespec="seconds")
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO txns (date, category, amount, note, type, chat_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (date, category, amount, note, type_, chat_id, created_at),
    )
    conn.commit()
    row_id = cur.lastrowid
    conn.close()
    return row_id


def undo_last(chat_id):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM txns WHERE chat_id = ? ORDER BY id DESC LIMIT 1", (chat_id,)
    ).fetchone()
    if row is None:
        conn.close()
        return None
    conn.execute("DELETE FROM txns WHERE id = ?", (row["id"],))
    conn.commit()
    conn.close()
    return dict(row)


def all_rows():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM txns ORDER BY date ASC, id ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def month_total(month, type_="expense"):
    conn = get_conn()
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM txns "
        "WHERE substr(date, 1, 7) = ? AND type = ?",
        (month, type_),
    ).fetchone()
    conn.close()
    return row["total"]


init_db()
