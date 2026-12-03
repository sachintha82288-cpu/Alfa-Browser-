import time

from alfa_browser.netlog import RequestLog, RequestRecord


def test_append_and_capacity():
    log = RequestLog(capacity=3)
    for i in range(5):
        log.append(RequestRecord(url=f"https://x/{i}", started_at=time.time() + i))
    records = log.records()
    assert len(records) == 3
    assert [r.url for r in records] == ["https://x/2", "https://x/3", "https://x/4"]


def test_filter_case_insensitive():
    log = RequestLog()
    log.append(RequestRecord(url="https://api.example.com/users"))
    log.append(RequestRecord(url="https://static.example.com/app.js"))
    assert len(log.filtered("API.")) == 1
    assert len(log.filtered("")) == 2
    assert len(log) == 2


def test_clear():
    log = RequestLog()
    log.append(RequestRecord(url="https://x"))
    log.clear()
    assert log.records() == ()
    assert len(log) == 0
