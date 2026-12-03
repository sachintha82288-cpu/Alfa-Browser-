"""Application entry point wiring profiles, storage and windows together."""

import os
import sys

from PyQt6.QtCore import QSettings, QStandardPaths
from PyQt6.QtWidgets import QApplication

from .browser_tab import RequestInterceptor, console_hook_script
from .bookmarks import BookmarkDB
from .history import HistoryDB
from .main_window import MainWindow
from .netlog import RequestLog

_running_windows = []


def open_main_window():
    from PyQt6.QtWebEngineCore import QWebEngineProfile

    app = QApplication.instance()
    settings = QSettings("AlfaBrowser", "AlfaBrowser")
    profile = QWebEngineProfile("alfa-default", app)
    log = RequestLog()
    profile.setUrlRequestInterceptor(RequestInterceptor(log, profile))
    profile.scripts().insert(console_hook_script())

    data_dir = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppLocalDataLocation
    )
    os.makedirs(data_dir, exist_ok=True)
    history = HistoryDB(os.path.join(data_dir, "history.db"))
    bookmarks = BookmarkDB(os.path.join(data_dir, "bookmarks.db"))

    window = MainWindow(profile, history, bookmarks, log, settings)
    _running_windows.append(window)
    window.destroyed.connect(
        lambda: _running_windows.remove(window) if window in _running_windows else None
    )
    window.show()
    return window


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    QApplication.setApplicationName("Alfa Browser")
    QApplication.setOrganizationName("AlfaBrowser")
    app = QApplication(argv)
    open_main_window()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
