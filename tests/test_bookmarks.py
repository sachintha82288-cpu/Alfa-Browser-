import time

from alfa_browser.bookmarks import BookmarkDB


def test_add_toggle_and_query():
    db = BookmarkDB()
    db.add("https://example.com", "Example", added_at=time.time())
    assert db.is_bookmarked("https://example.com")
    assert not db.is_bookmarked("https://other.com")
    rows = db.all()
    assert rows[0]["title"] == "Example"


def test_update_existing():
    db = BookmarkDB()
    db.add("https://example.com", "Old")
    db.add("https://example.com", "New")
    assert len(db.all()) == 1
    assert db.all()[0]["title"] == "New"


def test_remove_and_clear():
    db = BookmarkDB()
    db.add("https://example.com", "Example")
    db.remove("https://example.com")
    assert db.all() == []
    db.add("https://example.com", "Example")
    db.clear()
    assert db.all() == []
