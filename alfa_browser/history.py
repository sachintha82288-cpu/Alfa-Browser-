"""SQLite-backed browsing history. Pure logic, no Qt dependencies."""

import sqlite3
import time


class HistoryDB:
    def __init__(self, path=":memory:"):
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                visited_at REAL NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_history_visited ON history(visited_at DESC)"
        )
        self._conn.commit()

    def add(self, url, title="", visited_at=None):
        if not url:
            return
        if visited_at is None:
            visited_at = time.time()
        self._conn.execute(
            "INSERT INTO history (url, title, visited_at) VALUES (?, ?, ?)",
            (url, title, visited_at),
        )
        self._conn.commit()

    def recent(self, limit=50):
        cur = self._conn.execute(
            "SELECT url, title, visited_at FROM history ORDER BY visited_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in cur.fetchall()]

    def search(self, query, limit=50):
        like = f"%{query}%"
        cur = self._conn.execute(
            """
            SELECT url, title, visited_at FROM history
            WHERE url LIKE ? OR title LIKE ?
            ORDER BY visited_at DESC LIMIT ?
            """,
            (like, like, limit),
        )
        return [dict(row) for row in cur.fetchall()]

    def delete_url(self, url):
        self._conn.execute("DELETE FROM history WHERE url = ?", (url,))
        self._conn.commit()

    def clear(self):
        self._conn.execute("DELETE FROM history")
        self._conn.commit()

    def close(self):
        self._conn.close()
