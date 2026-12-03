from alfa_browser.urlutils import HOME_PAGE, looks_like_url, normalize_url, search_url


def test_search_query():
    assert normalize_url("sri lanka news") == search_url("sri lanka news")
    assert search_url("hello world").startswith("https://duckduckgo.com/?q=hello")


def test_bare_domain_gets_https():
    assert normalize_url("example.com") == "https://example.com"
    assert normalize_url("example.com/path?x=1") == "https://example.com/path?x=1"
    assert normalize_url("example.com:8080/admin") == "https://example.com:8080/admin"


def test_localhost_without_dot():
    assert normalize_url("localhost:3000") == "https://localhost:3000"
    assert normalize_url("127.0.0.1:8000") == "https://127.0.0.1:8000"


def test_full_url_passthrough():
    assert normalize_url("http://neverssl.com") == "http://neverssl.com"
    assert normalize_url("https://example.com/a") == "https://example.com/a"
    assert normalize_url("file:///tmp/x.html") == "file:///tmp/x.html"


def test_engine_selection():
    assert search_url("q", "google") == "https://www.google.com/search?q=q"
    assert search_url("q", "bing") == "https://www.bing.com/search?q=q"
    assert normalize_url("q", "google") == "https://www.google.com/search?q=q"


def test_looks_like_url():
    assert looks_like_url("example.com")
    assert not looks_like_url("two words")
    assert not looks_like_url("")
    assert looks_like_url("http://x")


def test_empty_and_special():
    assert normalize_url("") == ""
    assert normalize_url("   ") == ""
    assert normalize_url(HOME_PAGE) == HOME_PAGE
