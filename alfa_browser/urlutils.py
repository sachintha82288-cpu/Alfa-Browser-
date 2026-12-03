"""URL normalization helpers shared by the address bar and tests."""

from urllib.parse import quote_plus

SEARCH_ENGINES = {
    "duckduckgo": "https://duckduckgo.com/?q={}",
    "google": "https://www.google.com/search?q={}",
    "bing": "https://www.bing.com/search?q={}",
}

DEFAULT_ENGINE = "duckduckgo"

HOME_PAGE = "alfa://start"


def looks_like_url(text):
    """Return True when free-form text should be treated as a URL, not a search."""
    text = text.strip()
    if not text or " " in text:
        return False
    if text.startswith("localhost") or text.startswith("127.0.0.1"):
        return True
    if "://" in text:
        return True
    host = text.split("/")[0].split(":")[0]
    return "." in host and not host.endswith(".")


def search_url(query, engine=DEFAULT_ENGINE):
    template = SEARCH_ENGINES.get(engine, SEARCH_ENGINES[DEFAULT_ENGINE])
    return template.format(quote_plus(query))


def normalize_url(text, engine=DEFAULT_ENGINE):
    """Turn address-bar input into a loadable URL."""
    text = text.strip()
    if not text:
        return ""
    if text == HOME_PAGE or text.startswith("alfa://"):
        return text
    if looks_like_url(text):
        if "://" not in text:
            return "https://" + text
        return text
    return search_url(text, engine)
