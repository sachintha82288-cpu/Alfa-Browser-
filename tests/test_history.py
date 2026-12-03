import time

from alfa_browser.history import HistoryDB


def test_add_and_recent():
    db = HistoryDB()
    db.add("https://a.example", "A", visited_at=100.0)
    db.add("https://b.example", "B", visited_at=200.0)
    rows = db.recent()
    assert [r["url"] for r in rows] == ["https://b.example", "https://a.example"]
    assert rows[0]["title"] == "B"


def test_search():
    db = HistoryDB()
    db.add("https://python.org", "Python", visited_at=1.0)
    db.add("https://rustlang.org", "Rust", visited_at=2.0)
    assert db.search("python")[0]["url"] == "https://python.org"
    assert db.search("Rust")[0]["url"] == "https://rustlang.org"
    assert db.search("nomatch") == []


def test_delete_and_clear():
    db = HistoryDB()
    db.add("https://a.example", visited_at=time.time())
    db.add("https://b.example", visited_at=time.time())
    db.delete_url("https://a.example")
    assert len(db.recent()) == 1
    db.clear()
    assert db.recent() == []


def test_empty_url_ignored():
    db = HistoryDB()
    db.add("", "ignored")
    assert db.recent() == []
