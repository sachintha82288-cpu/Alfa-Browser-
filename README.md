# Alfa Browser

A high quality desktop web browser with a built-in debugging suite, powered by
Qt WebEngine (Chromium).

## Features

- Chromium rendering engine (Qt WebEngine) with multi-tab browsing
- Address bar with smart detection (URL vs. search) and three search engines
  (DuckDuckGo, Google, Bing)
- Browsing history and bookmarks, persisted in SQLite
- Download manager with progress dialog
- Private windows (off-the-record profiles, no history)
- Open local files, view source, find in page, zoom controls
- User agent switcher (Chrome/Firefox/Safari profiles)
- Styled start page with quick links

## Debugging Tools (F12 / Ctrl+Shift+I)

The dockable **Debugging Tools** panel includes:

| Panel | What it does |
| --- | --- |
| **Inspector** | Full Chromium DevTools (Elements, Styles, Network, Sources, …) embedded in a dock |
| **Console** | Live capture of `console.log/info/warn/error`, JS errors and unhandled promise rejections, plus a JavaScript evaluation prompt against the current page |
| **Network** | Every request intercepted in real time — method, resource type, navigation kind, URL — with filtering |
| **Cookies** | Browse all cookies for the profile, delete individual cookies |
| **Performance** | Navigation timing (DNS, connect, TLS, TTFB, download, DOMContentLoaded, load) and the 15 slowest resources |

## Install

Requires Python 3.10+ and Qt/Chromium system libraries.

```bash
pip install -r requirements.txt
```

On minimal Linux systems install the Qt runtime dependencies, e.g. on Debian/Ubuntu:

```bash
sudo apt install libgl1 libegl1 libxkbcommon0 libdbus-1-3 libfontconfig1 \
    libnss3 libxcomposite1 libxdamage1 libxrandr2 libxtst6 libasound2
```

## Run

```bash
python -m alfa_browser
```

or, after `pip install .`:

```bash
alfa-browser
```

## Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+T` / `Ctrl+W` | New tab / close tab |
| `Ctrl+N` / `Ctrl+Shift+N` | New window / private window |
| `Ctrl+L` style address bar | Focus the address bar and type |
| `F12` / `Ctrl+Shift+I` | Toggle debugging tools |
| `Ctrl+Shift+C` | Inspect element |
| `Ctrl+Shift+R` | Hard reload (bypass cache) |
| `Ctrl+H` / `Ctrl+J` / `Ctrl+Shift+B` | History / downloads / bookmarks |
| `Ctrl+F` / `Ctrl+U` | Find in page / view source |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Zoom in / out / reset |

## Development

```bash
pip install pytest
pytest
```

Project layout:

```
alfa_browser/
  app.py           entry point, profiles and storage wiring
  main_window.py   main window, toolbar, menus, tabs
  browser_tab.py   tab engine: console hook, request interceptor, timing capture
  debug_panel.py   Inspector / Console / Network / Cookies / Performance dock
  dialogs.py       history, bookmarks and downloads dialogs
  history.py       SQLite history store (pure logic)
  bookmarks.py     SQLite bookmark store (pure logic)
  netlog.py        thread-safe network request log (pure logic)
  urlutils.py      URL/search normalization (pure logic)
  startpage.py     styled start page HTML
tests/             unit tests for the pure-logic modules
```
