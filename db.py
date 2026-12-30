"""All the database code. The screen never writes SQL itself."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta

# Flet provides a private, writable data folder on each device
DB_PATH = os.path.join(os.getenv("FLET_APP_STORAGE_DATA", "."), "self_app.db")


@contextmanager
def connect():
    con = sqlite3.connect(DB_PATH)
    try:
        with con:  # saves on success, rolls back on error
            yield con
    finally:
        con.close()


def setup():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY,
                list_name TEXT NOT NULL DEFAULT 'daily',
                title TEXT NOT NULL,
                target INTEGER NOT NULL,
                period TEXT NOT NULL,          -- 'day' or 'week'
                created_at TEXT NOT NULL,
                archived INTEGER NOT NULL DEFAULT 0
            )""")
        con.execute("""
            CREATE TABLE IF NOT EXISTS completions (
                id INTEGER PRIMARY KEY,
                item_id INTEGER NOT NULL REFERENCES items(id),
                done_at TEXT NOT NULL
            )""")


def now():
    return datetime.now().isoformat(timespec="seconds")


def period_start(period):
    today = date.today()
    if period == "week":
        today -= timedelta(days=today.weekday())  # Monday
    return today.isoformat()


def add_item(title, target, period, list_name="daily"):
    with connect() as con:
        con.execute(
            "INSERT INTO items (list_name, title, target, period, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (list_name, title, target, period, now()),
        )


def get_items(list_name="daily"):
    """Return (id, title, target, period, count so far) for each item."""
    with connect() as con:
        rows = con.execute(
            "SELECT id, title, target, period FROM items "
            "WHERE list_name = ? AND archived = 0 ORDER BY id",
            (list_name,),
        ).fetchall()
        result = []
        for item_id, title, target, period in rows:
            count = con.execute(
                "SELECT COUNT(*) FROM completions "
                "WHERE item_id = ? AND done_at >= ?",
                (item_id, period_start(period)),
            ).fetchone()[0]
            result.append((item_id, title, target, period, count))
    return result


def log_completion(item_id):
    with connect() as con:
        con.execute(
            "INSERT INTO completions (item_id, done_at) VALUES (?, ?)",
            (item_id, now()),
        )


def undo_completion(item_id, period):
    """Remove the latest log from today (or this week)."""
    with connect() as con:
        con.execute(
            "DELETE FROM completions WHERE id = ("
            "SELECT id FROM completions WHERE item_id = ? AND done_at >= ? "
            "ORDER BY id DESC LIMIT 1)",
            (item_id, period_start(period)),
        )


def archive_item(item_id):
    """Hide an item but keep its history for the stats later."""
    with connect() as con:
        con.execute("UPDATE items SET archived = 1 WHERE id = ?", (item_id,))
