"""Main browser window: toolbar, tabs, menus and the debugging dock."""

from PyQt6.QtCore import Qt, QStandardPaths, QUrl
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QTabWidget,
    QToolButton,
    QWidget,
)

from . import urlutils
from .browser_tab import BrowserTab
from .debug_panel import DebugPanel
from .dialogs import BookmarksDialog, DownloadsDialog, HistoryDialog

USER_AGENTS = {
    "Default (Alfa)": "",
    "Chrome / Windows": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Chrome / Android": (
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
    ),
    "Firefox / Linux": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"
    ),
    "Safari / macOS": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/17.5 Safari/605.1.15"
    ),
}


class MainWindow(QMainWindow):
    def __init__(self, profile, history, bookmarks, request_log, settings, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.history = history
        self.bookmarks = bookmarks
        self.settings = settings
        self.private = profile.isOffTheRecord()
        self.downloads_dialog = None

        self.setWindowTitle("Alfa Browser")
        self.resize(1280, 820)

        self._build_tabs()
        self._build_toolbar()
        self._build_debug_panel(request_log)
        self._build_menus()
        self._build_status_bar()
        self._connect_profile()

        self.add_tab(start=True)
        self._apply_user_agent()

    def _build_tabs(self):
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_current_tab_changed)
        corner = QToolButton()
        corner.setText("+")
        corner.clicked.connect(lambda: self.add_tab())
        self.tabs.setCornerWidget(corner, Qt.Corner.TopLeftCorner)
        self.setCentralWidget(self.tabs)

    def _build_toolbar(self):
        toolbar = self.addToolBar("Navigation")
        toolbar.setMovable(False)

        self.back_action = QAction("Back", self)
        self.forward_action = QAction("Forward", self)
        self.reload_action = QAction("Reload", self)
        self.home_action = QAction("Home", self)

        self.back_action.setShortcut(QKeySequence.StandardKey.Back)
        self.forward_action.setShortcut(QKeySequence.StandardKey.Forward)
        self.back_action.triggered.connect(lambda: self.current_tab().back())
        self.forward_action.triggered.connect(lambda: self.current_tab().forward())
        self.reload_action.triggered.connect(lambda: self.current_tab().reload())
        self.reload_action.setShortcut(QKeySequence("F5"))
        self.home_action.triggered.connect(lambda: self.current_tab().load_home())

        for action in (self.back_action, self.forward_action, self.reload_action, self.home_action):
            toolbar.addAction(action)

        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Search the web or type a URL")
        self.url_bar.returnPressed.connect(self._load_from_url_bar)
        self.url_bar.setMinimumWidth(420)
        toolbar.addWidget(self.url_bar)

        self.bookmark_action = QAction("☆", self)
        self.bookmark_action.setToolTip("Bookmark this page")
        self.bookmark_action.triggered.connect(self._toggle_bookmark)
        toolbar.addAction(self.bookmark_action)

    def _build_debug_panel(self, request_log):
        self.debug_panel = DebugPanel(self.profile, request_log, self)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.debug_panel)

    def _build_menus(self):
        file_menu = self.menuBar().addMenu("&File")
        file_menu.addAction("New &Tab", self._new_tab_action, QKeySequence("Ctrl+T"))
        file_menu.addAction("New &Window", self._new_window_action, QKeySequence("Ctrl+N"))
        file_menu.addAction(
            "New &Private Window", self._new_private_window_action, QKeySequence("Ctrl+Shift+N")
        )
        file_menu.addSeparator()
        file_menu.addAction("&Open File…", self._open_file, QKeySequence.StandardKey.Open)
        file_menu.addSeparator()
        file_menu.addAction("&Quit", QApplication.quit, QKeySequence("Ctrl+Q"))

        edit_menu = self.menuBar().addMenu("&Edit")
        edit_menu.addAction("Find in Page…", self._find_in_page, QKeySequence("Ctrl+F"))
        edit_menu.addSeparator()
        edit_menu.addAction("&History…", self.show_history, QKeySequence("Ctrl+H"))
        edit_menu.addAction("&Bookmarks…", self.show_bookmarks, QKeySequence("Ctrl+Shift+B"))
        edit_menu.addAction("&Downloads…", self.show_downloads, QKeySequence("Ctrl+J"))

        view_menu = self.menuBar().addMenu("&View")
        view_menu.addAction("Zoom In", lambda: self._zoom(0.1), QKeySequence("Ctrl++"))
        view_menu.addAction("Zoom Out", lambda: self._zoom(-0.1), QKeySequence("Ctrl+-"))
        view_menu.addAction("Reset Zoom", lambda: self._zoom(0.0), QKeySequence("Ctrl+0"))
        view_menu.addSeparator()
        view_menu.addAction("View Source", lambda: self.current_tab().view_source(), QKeySequence("Ctrl+U"))

        tools_menu = self.menuBar().addMenu("&Tools")
        self.debug_action = QAction("Show &Debugging Tools", self)
        self.debug_action.setShortcuts([QKeySequence("F12"), QKeySequence("Ctrl+Shift+I")])
        self.debug_action.triggered.connect(self.debug_panel.toggle)
        tools_menu.addAction(self.debug_action)
        tools_menu.addAction(
            "Inspect Element", self.debug_panel.show_inspector, QKeySequence("Ctrl+Shift+C")
        )
        tools_menu.addAction("Hard Reload (bypass cache)", lambda: self.current_tab().reload_bypass_cache(), QKeySequence("Ctrl+Shift+R"))
        self._build_ua_menu(tools_menu)

        help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction("About Alfa Browser", self._about)

    def _build_ua_menu(self, tools_menu):
        ua_menu = tools_menu.addMenu("User Agent")
        ua_group = []
        for name, value in USER_AGENTS.items():
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(value == USER_AGENTS["Default (Alfa)"])
            action.triggered.connect(lambda _checked, v=value: self._set_user_agent(v))
            ua_menu.addAction(action)
            ua_group.append(action)

    def _build_status_bar(self):
        self.status_link = QLabel()
        self.statusBar().addWidget(self.status_link, 1)
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(220)
        self.progress.setVisible(False)
        self.statusBar().addPermanentWidget(self.progress)

    def _connect_profile(self):
        self.profile.downloadRequested.connect(self._on_download_requested)

    def add_tab(self, url=None, background=False, start=False):
        tab = BrowserTab(self.profile, self.history)
        tab.progress_changed.connect(self._on_progress)
        tab.loading_changed.connect(self._on_loading_changed)
        tab.new_tab_requested.connect(self._on_new_tab_requested)
        tab.urlChanged.connect(lambda _url: self._sync_url_bar())
        tab.titleChanged.connect(lambda _title: self._sync_tab_labels())
        tab.linkHovered.connect(self.status_link.setText)
        tab.loadFinished.connect(lambda _ok: self._sync_bookmark_star())

        index = self.tabs.addTab(tab, "New Tab")
        if url:
            tab.load_url(url)
        elif start:
            tab.set_start_page()
        if not background:
            self.tabs.setCurrentIndex(index)
        self._sync_tab_labels()
        return tab

    def close_tab(self, index):
        if self.tabs.count() <= 1:
            self.close()
            return
        widget = self.tabs.widget(index)
        if isinstance(widget, BrowserTab):
            if self.debug_panel.inspector.bound_tab is widget:
                self.debug_panel.inspector.detach()
            widget.deleteLater()
        self.tabs.removeTab(index)

    def current_tab(self):
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, BrowserTab) else None

    def show_history(self):
        HistoryDialog(self.history, self._open_url_in_current, self).exec()

    def show_bookmarks(self):
        BookmarksDialog(self.bookmarks, self._open_url_in_current, self).exec()

    def show_downloads(self):
        if self.downloads_dialog is None:
            self.downloads_dialog = DownloadsDialog(self)
        self.downloads_dialog.show()
        self.downloads_dialog.raise_()

    def _open_url_in_current(self, url):
        if url:
            self.current_tab().load_url(url)

    def _load_from_url_bar(self):
        self.current_tab().load_url(self.url_bar.text())

    def _new_tab_action(self):
        self.add_tab()

    def _new_window_action(self):
        self._spawn_window(private=False)

    def _new_private_window_action(self):
        self._spawn_window(private=True)

    def _spawn_window(self, private):
        from PyQt6.QtWebEngineCore import QWebEngineProfile

        from .netlog import RequestLog

        if private:
            from .browser_tab import RequestInterceptor

            profile = QWebEngineProfile(self)
            log = RequestLog()
            profile.setUrlRequestInterceptor(RequestInterceptor(log, profile))
            window = MainWindow(
                profile,
                self.history,
                self.bookmarks,
                log,
                self.settings,
            )
            window.setAttribute(QWidget.WidgetAttribute.WA_DeleteOnClose)
            window.show()
        else:
            from .app import open_main_window

            open_main_window()

    def _open_file(self):
        path, _filter = QFileDialog.getOpenFileName(self, "Open File")
        if path:
            self.current_tab().load(QUrl.fromLocalFile(path))

    def _find_in_page(self):
        from PyQt6.QtWidgets import QInputDialog

        text, ok = QInputDialog.getText(self, "Find in Page", "Text:")
        if ok and text:
            self.current_tab().page().findText(text)

    def _zoom(self, delta):
        tab = self.current_tab()
        if delta == 0.0:
            tab.setZoomFactor(1.0)
        else:
            tab.setZoomFactor(max(0.3, min(5.0, tab.zoomFactor() + delta)))

    def _toggle_bookmark(self):
        tab = self.current_tab()
        if tab is None:
            return
        url = tab.url().toString()
        if not url or url.startswith(urlutils.HOME_PAGE):
            return
        if self.bookmarks.is_bookmarked(url):
            self.bookmarks.remove(url)
        else:
            self.bookmarks.add(url, tab.title())
        self._sync_bookmark_star()

    def _sync_bookmark_star(self):
        tab = self.current_tab()
        if tab is None:
            return
        url = tab.url().toString()
        marked = bool(url) and self.bookmarks.is_bookmarked(url)
        self.bookmark_action.setText("★" if marked else "☆")

    def _sync_url_bar(self):
        tab = self.current_tab()
        if tab is None:
            return
        url = tab.url().toString()
        if url.startswith("data:"):
            url = urlutils.HOME_PAGE
        if url and not self.url_bar.hasFocus():
            self.url_bar.setText(url)
        self._sync_bookmark_star()

    def _sync_tab_labels(self):
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, BrowserTab):
                title = widget.title() or widget.url().toString() or "New Tab"
                if len(title) > 24:
                    title = title[:23] + "…"
                self.tabs.setTabText(index, title)
        self._sync_url_bar()

    def _on_current_tab_changed(self, _index):
        self._sync_url_bar()
        self._sync_tab_labels()
        self.debug_panel.set_active_tab(self.current_tab())

    def _on_new_tab_requested(self, tab, background):
        tab.progress_changed.connect(self._on_progress)
        tab.loading_changed.connect(self._on_loading_changed)
        tab.new_tab_requested.connect(self._on_new_tab_requested)
        tab.urlChanged.connect(lambda _url: self._sync_url_bar())
        tab.titleChanged.connect(lambda _title: self._sync_tab_labels())
        tab.linkHovered.connect(self.status_link.setText)
        tab.loadFinished.connect(lambda _ok: self._sync_bookmark_star())
        index = self.tabs.addTab(tab, "New Tab")
        if not background:
            self.tabs.setCurrentIndex(index)

    def _on_progress(self, value):
        self.progress.setVisible(0 < value < 100)
        self.progress.setValue(value)

    def _on_loading_changed(self, loading):
        self.reload_action.setText("Stop" if loading else "Reload")

    def _on_download_requested(self, download):
        downloads_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DownloadLocation
        )
        download.setDownloadDirectory(downloads_dir)
        download.accept()
        self.statusBar().showMessage(f"Downloading {download.downloadFileName()}…", 5000)
        if self.downloads_dialog is not None and self.downloads_dialog.isVisible():
            self.downloads_dialog.add_download(download)

    def _set_user_agent(self, value):
        self.settings.setValue("user_agent", value)
        self._apply_user_agent()

    def _apply_user_agent(self):
        value = self.settings.value("user_agent", "")
        self.profile.setHttpUserAgent(value or None)

    def _about(self):
        from PyQt6.QtWidgets import QMessageBox

        from . import __version__

        QMessageBox.about(
            self,
            "About Alfa Browser",
            f"<b>Alfa Browser {__version__}</b><br>"
            "A high quality web browser with built-in debugging tools.<br>"
            "Powered by Qt WebEngine (Chromium).",
        )

    def closeEvent(self, event):
        if self.private:
            self.profile.deleteLater()
        super().closeEvent(event)
