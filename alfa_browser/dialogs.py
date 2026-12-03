"""Simple management dialogs for history, bookmarks and downloads."""

from PyQt6.QtCore import Qt
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)


class HistoryDialog(QDialog):
    def __init__(self, history, on_open_url, parent=None):
        super().__init__(parent)
        self.history = history
        self.on_open_url = on_open_url
        self.setWindowTitle("Browsing History")
        self.resize(680, 460)

        layout = QVBoxLayout(self)
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search history")
        search_row.addWidget(self.search, 1)
        layout.addLayout(search_row)

        self.list = QListWidget()
        self.list.setWordWrap(True)
        layout.addWidget(self.list, 1)

        buttons = QHBoxLayout()
        open_btn = QPushButton("Open")
        delete_btn = QPushButton("Delete selected")
        clear_btn = QPushButton("Clear all")
        close_btn = QPushButton("Close")
        buttons.addWidget(open_btn)
        buttons.addWidget(delete_btn)
        buttons.addStretch(1)
        buttons.addWidget(clear_btn)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

        self.search.textChanged.connect(self.refresh)
        open_btn.clicked.connect(self._open_selected)
        delete_btn.clicked.connect(self._delete_selected)
        clear_btn.clicked.connect(self._clear_all)
        close_btn.clicked.connect(self.reject)
        self.list.itemDoubleClicked.connect(lambda _item: self._open_selected())
        self.refresh()

    def refresh(self):
        self.list.clear()
        query = self.search.text().strip()
        rows = self.history.search(query) if query else self.history.recent(200)
        for row in rows:
            title = row["title"] or row["url"]
            item = QListWidgetItem(f"{title}\n{row['url']}")
            item.setData(Qt.ItemDataRole.UserRole, row["url"])
            self.list.addItem(item)
        self.list.setCurrentRow(0)

    def _open_selected(self):
        item = self.list.currentItem()
        if item:
            self.on_open_url(item.data(Qt.ItemDataRole.UserRole))
            self.accept()

    def _delete_selected(self):
        item = self.list.currentItem()
        if item:
            self.history.delete_url(item.data(Qt.ItemDataRole.UserRole))
            self.refresh()

    def _clear_all(self):
        self.history.clear()
        self.refresh()


class BookmarksDialog(QDialog):
    def __init__(self, bookmarks, on_open_url, parent=None):
        super().__init__(parent)
        self.bookmarks = bookmarks
        self.on_open_url = on_open_url
        self.setWindowTitle("Bookmarks")
        self.resize(620, 420)

        layout = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setWordWrap(True)
        layout.addWidget(self.list, 1)

        buttons = QHBoxLayout()
        open_btn = QPushButton("Open")
        delete_btn = QPushButton("Delete")
        close_btn = QPushButton("Close")
        buttons.addWidget(open_btn)
        buttons.addWidget(delete_btn)
        buttons.addStretch(1)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

        open_btn.clicked.connect(self._open_selected)
        delete_btn.clicked.connect(self._delete_selected)
        close_btn.clicked.connect(self.reject)
        self.list.itemDoubleClicked.connect(lambda _item: self._open_selected())
        self.refresh()

    def refresh(self):
        self.list.clear()
        for row in self.bookmarks.all():
            title = row["title"] or row["url"]
            item = QListWidgetItem(f"{title}\n{row['url']}")
            item.setData(Qt.ItemDataRole.UserRole, row["url"])
            self.list.addItem(item)
        self.list.setCurrentRow(0)

    def _open_selected(self):
        item = self.list.currentItem()
        if item:
            self.on_open_url(item.data(Qt.ItemDataRole.UserRole))
            self.accept()

    def _delete_selected(self):
        item = self.list.currentItem()
        if item:
            self.bookmarks.remove(item.data(Qt.ItemDataRole.UserRole))
            self.refresh()


class DownloadsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Downloads")
        self.resize(620, 360)
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        layout.addWidget(self.list, 1)
        buttons = QHBoxLayout()
        close_btn = QPushButton("Close")
        buttons.addStretch(1)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)
        close_btn.clicked.connect(self.reject)

    def add_download(self, item):
        entry = QListWidgetItem(self._describe(item, 0, item.totalBytes()))
        self.list.insertItem(0, entry)

        def update():
            entry.setText(self._describe(item, item.receivedBytes(), item.totalBytes()))

        item.receivedBytesChanged.connect(update)
        item.isFinishedChanged.connect(update)
        update()

    @staticmethod
    def _describe(item, received, total):
        state = {
            QWebEngineDownloadRequest.DownloadState.DownloadRequested: "Requested",
            QWebEngineDownloadRequest.DownloadState.DownloadInProgress: "Downloading",
            QWebEngineDownloadRequest.DownloadState.DownloadCompleted: "Completed",
            QWebEngineDownloadRequest.DownloadState.DownloadCancelled: "Cancelled",
            QWebEngineDownloadRequest.DownloadState.DownloadInterrupted: "Interrupted",
        }.get(item.state(), str(item.state()))
        if total > 0:
            size = f"{received / 1_048_576:.1f} / {total / 1_048_576:.1f} MB"
        else:
            size = f"{received / 1_048_576:.1f} MB"
        return f"{item.downloadFileName()} — {size} — {state}"
