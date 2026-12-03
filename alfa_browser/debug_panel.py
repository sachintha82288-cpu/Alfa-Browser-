"""Dockable debugging panel: DevTools inspector, console, network, cookies, timing."""

import json
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

CONSOLE_LEVEL_COLORS = {
    "error": "#ff6b6b",
    "warn": "#ffd166",
    "info": "#8ecae6",
    "debug": "#9aa3c7",
    "log": "#e8eaf6",
}


class InspectorTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.view = QWebEngineView(self)
        layout.addWidget(self.view)
        self.bound_tab = None

    def attach(self, tab):
        self.bound_tab = tab
        if tab is not None:
            tab.bind_devtools(self.view.page())

    def detach(self):
        if self.bound_tab is not None:
            self.bound_tab.unbind_devtools()
        self.bound_tab = None


class ConsoleTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tab = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(2000)
        self.output.setPlaceholderText("Console messages from the current page…")

        controls = QHBoxLayout()
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Filter messages")
        refresh_btn = QPushButton("Refresh")
        clear_btn = QPushButton("Clear")
        controls.addWidget(QLabel("Filter"))
        controls.addWidget(self.filter, 1)
        controls.addWidget(refresh_btn)
        controls.addWidget(clear_btn)

        eval_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("JavaScript to evaluate in the current page (Enter to run)")
        run_btn = QPushButton("Run")
        eval_row.addWidget(self.input, 1)
        eval_row.addWidget(run_btn)

        layout.addWidget(self.output, 1)
        layout.addLayout(controls)
        layout.addLayout(eval_row)

        refresh_btn.clicked.connect(self.refresh)
        clear_btn.clicked.connect(self.output.clear)
        run_btn.clicked.connect(self.run_input)
        self.input.returnPressed.connect(self.run_input)
        self.filter.textChanged.connect(self._apply_filter)
        self._entries = []

    def set_tab(self, tab):
        self.tab = tab
        if tab is not None:
            tab.console_captured.connect(self._on_captured, Qt.ConnectionType.UniqueConnection)
            self.refresh()

    def refresh(self):
        if self.tab is not None:
            self.tab.collect_console()

    def _on_captured(self, raw):
        try:
            self._entries = json.loads(raw)
        except (TypeError, ValueError):
            self._entries = []
        self._render()

    def _render(self):
        needle = self.filter.text().lower()
        self.output.clear()
        for entry in self._entries:
            text = f"[{entry.get('level', 'log')}] {entry.get('text', '')}"
            if needle and needle not in text.lower():
                continue
            color = CONSOLE_LEVEL_COLORS.get(entry.get("level", "log"), "#e8eaf6")
            self.output.appendHtml(f'<span style="color:{color}; white-space:pre-wrap">{_escape(text)}</span>')

    def _apply_filter(self):
        self._render()

    def run_input(self):
        source = self.input.text().strip()
        if not source or self.tab is None:
            return

        def done(result):
            self.output.appendHtml(
                f'<span style="color:#7c9cff">›</span> '
                f'<span style="color:#e8eaf6; white-space:pre-wrap">{_escape(source)}</span>'
            )
            self.output.appendHtml(
                f'<span style="color:#9aa3c7; white-space:pre-wrap">{_escape(repr(result))}</span>'
            )

        self.tab.run_javascript(source, done)


class NetworkTab(QWidget):
    REFRESH_MS = 800

    def __init__(self, request_log, parent=None):
        super().__init__(parent)
        self.request_log = request_log
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        controls = QHBoxLayout()
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Filter by URL")
        self.count_label = QLabel("0 requests")
        clear_btn = QPushButton("Clear")
        controls.addWidget(self.filter, 1)
        controls.addWidget(self.count_label)
        controls.addWidget(clear_btn)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Time", "Method", "Type", "URL"])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        layout.addLayout(controls)
        layout.addWidget(self.table, 1)

        self.filter.textChanged.connect(self.refresh)
        clear_btn.clicked.connect(self._clear)
        self._timer = QTimer(self)
        self._timer.setInterval(self.REFRESH_MS)
        self._timer.timeout.connect(self.refresh)

    def set_active(self, active):
        if active:
            self.refresh()
            self._timer.start()
        else:
            self._timer.stop()

    def refresh(self):
        records = self.request_log.filtered(self.filter.text())
        self.count_label.setText(f"{len(records)} requests")
        self.table.setRowCount(len(records))
        for row, rec in enumerate(records):
            time_item = QTableWidgetItem(datetime.fromtimestamp(rec.started_at).strftime("%H:%M:%S.%f")[:-3])
            method_item = QTableWidgetItem(rec.method)
            type_item = QTableWidgetItem(rec.resource_type)
            url_item = QTableWidgetItem(rec.url)
            if rec.navigation_type not in ("Other",):
                type_item.setText(f"{rec.resource_type} ({rec.navigation_type})")
            self.table.setItem(row, 0, time_item)
            self.table.setItem(row, 1, method_item)
            self.table.setItem(row, 2, type_item)
            self.table.setItem(row, 3, url_item)

    def _clear(self):
        self.request_log.clear()
        self.refresh()


class CookiesTab(QWidget):
    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self.profile = profile
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        controls = QHBoxLayout()
        self.count_label = QLabel("0 cookies")
        refresh_btn = QPushButton("Refresh")
        delete_btn = QPushButton("Delete selected")
        controls.addWidget(self.count_label, 1)
        controls.addWidget(refresh_btn)
        controls.addWidget(delete_btn)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Domain", "Name", "Path", "Secure", "HttpOnly"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        layout.addLayout(controls)
        layout.addWidget(self.table, 1)
        refresh_btn.clicked.connect(self.refresh)
        delete_btn.clicked.connect(self._delete_selected)
        self._cookies = []
        self.profile.cookieStore().cookieAdded.connect(self._on_cookie_added)

    def refresh(self):
        self._cookies = []
        self._render()
        self.profile.cookieStore().loadAllCookies()

    def _on_cookie_added(self, cookie):
        for existing in self._cookies:
            if (
                existing.domain() == cookie.domain()
                and existing.name() == cookie.name()
                and existing.path() == cookie.path()
            ):
                self._cookies.remove(existing)
        self._cookies.append(cookie)
        self._render()

    def _render(self):
        self.count_label.setText(f"{len(self._cookies)} cookies")
        self.table.setRowCount(len(self._cookies))
        for row, cookie in enumerate(self._cookies):
            self.table.setItem(row, 0, QTableWidgetItem(cookie.domain()))
            self.table.setItem(row, 1, QTableWidgetItem(cookie.name().data().decode()))
            self.table.setItem(row, 2, QTableWidgetItem(cookie.path()))
            self.table.setItem(row, 3, QTableWidgetItem("yes" if cookie.isSecure() else "no"))
            self.table.setItem(row, 4, QTableWidgetItem("yes" if cookie.isHttpOnly() else "no"))
            self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, row)

    def _delete_selected(self):
        store = self.profile.cookieStore()
        rows = sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True)
        for row in rows:
            cookie = self._cookies[row]
            domain = cookie.domain().lstrip(".")
            origin = QUrl(f"https://{domain}")
            store.deleteCookie(cookie, origin)
            del self._cookies[row]
        self._render()


class PerformanceTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tab = None
        self._timing = None
        self._resources = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self.summary = QLabel("No navigation captured yet.")
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.summary.setStyleSheet("font-size: 14px; padding: 6px;")

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Duration (ms)", "Resource URL"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        controls = QHBoxLayout()
        refresh_btn = QPushButton("Refresh")
        controls.addWidget(refresh_btn, 1)
        controls.setAlignment(refresh_btn, Qt.AlignmentFlag.AlignRight)
        refresh_btn.clicked.connect(self.refresh)

        layout.addWidget(self.summary)
        layout.addWidget(QLabel("Slowest resources (top 15)"))
        layout.addWidget(self.table, 1)
        layout.addLayout(controls)

    def set_tab(self, tab):
        self.tab = tab
        if tab is None:
            return
        try:
            tab.timing_captured.disconnect(self._on_timing)
            tab.resources_captured.disconnect(self._on_resources)
        except TypeError:
            pass
        tab.timing_captured.connect(self._on_timing)
        tab.resources_captured.connect(self._on_resources)
        self.refresh()

    def refresh(self):
        if self.tab is not None:
            self.tab.collect_timing()

    def _on_timing(self, raw):
        try:
            self._timing = json.loads(raw) if raw else None
        except (TypeError, ValueError):
            self._timing = None
        self._render_summary()

    def _on_resources(self, raw):
        try:
            self._resources = json.loads(raw) if raw else []
        except (TypeError, ValueError):
            self._resources = []
        self._render_table()

    def _render_summary(self):
        t = self._timing
        if not t:
            self.summary.setText("No navigation timing available for this page.")
            return

        def ms(key):
            value = t.get(key, -1)
            return "—" if value is None or value < 0 else f"{value:.0f} ms"

        self.summary.setText(
            "   ".join(
                [
                    f"DNS: {ms('dns')}",
                    f"Connect: {ms('connect')}",
                    f"TLS: {ms('tls')}",
                    f"TTFB: {ms('ttfb')}",
                    f"Download: {ms('download')}",
                    f"DOMContentLoaded: {ms('domContentLoaded')}",
                    f"Load: {ms('load')}",
                ]
            )
        )

    def _render_table(self):
        self.table.setRowCount(len(self._resources))
        for row, entry in enumerate(self._resources):
            self.table.setItem(row, 0, QTableWidgetItem(f"{entry.get('duration', 0)}"))
            self.table.setItem(row, 1, QTableWidgetItem(entry.get("url", "")))


def _escape(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


class DebugPanel(QDockWidget):
    def __init__(self, profile, request_log, parent=None):
        super().__init__("Debugging Tools", parent)
        self.setObjectName("alfa-debug-panel")
        self.setAllowedAreas(
            Qt.DockWidgetArea.BottomDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )

        self.inspector = InspectorTab(self)
        self.console = ConsoleTab(self)
        self.network = NetworkTab(request_log, self)
        self.cookies = CookiesTab(profile, self)
        self.performance = PerformanceTab(self)
        self.current_tab = None

        self.tabs = QTabWidget()
        self.tabs.addTab(self.inspector, "Inspector")
        self.tabs.addTab(self.console, "Console")
        self.tabs.addTab(self.network, "Network")
        self.tabs.addTab(self.cookies, "Cookies")
        self.tabs.addTab(self.performance, "Performance")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.visibilityChanged.connect(self._on_visibility_changed)

        self.setWidget(self.tabs)
        self.hide()

    def set_active_tab(self, tab):
        self.current_tab = tab
        self.console.set_tab(tab)
        self.performance.set_tab(tab)
        if self.tabs.currentWidget() is self.inspector and self.isVisible():
            self.inspector.attach(tab)

    def _on_tab_changed(self, index):
        widget = self.tabs.widget(index)
        if widget is self.inspector:
            self.inspector.attach(self.current_tab)
        elif widget is self.network:
            self.network.refresh()

    def _on_visibility_changed(self, visible):
        if not visible:
            self.inspector.detach()
            self.network.set_active(False)
        else:
            self.inspector.attach(self.current_tab)
            self.network.set_active(True)

    def show_inspector(self):
        self.show()
        self.raise_()
        self.tabs.setCurrentWidget(self.inspector)
        self.inspector.attach(self.current_tab)

    def toggle(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.console.refresh()
