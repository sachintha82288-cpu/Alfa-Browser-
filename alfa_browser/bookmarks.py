"""SQLite-backed bookmarks. Pure logic, no Qt dependencies."""

import sqlite3


class BookmarkDB:
    def __init__(self, path=":memory:"):
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookmarks (
                url TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                added_at REAL NOT NULL DEFAULT 0
            )
            """
        )
        self._conn.commit()

    def add(self, url, title="", added_at=0.0):
        if not url:
            return
        self._conn.execute(
            """
            INSERT INTO bookmarks (url, title, added_at) VALUES (?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET title = excluded.title
            """,
            (url, title, added_at),
        )
        self._conn.commit()

    def remove(self, url):
        self._conn.execute("DELETE FROM bookmarks WHERE url = ?", (url,))
        self._conn.commit()

    def is_bookmarked(self, url):
        cur = self._conn.execute(
            "SELECT 1 FROM bookmarks WHERE url = ?", (url,)
        )
        return cur.fetchone() is not None

    def all(self):
        cur = self._conn.execute(
            "SELECT url, title, added_at FROM bookmarks ORDER BY added_at DESC"
        )
        return [dict(row) for row in cur.fetchall()]

    def clear(self):
        self._conn.execute("DELETE FROM bookmarks")
        self._conn.commit()

    def close(self):
        self._conn.close()
