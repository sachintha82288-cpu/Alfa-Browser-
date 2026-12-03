"""Browser tab: a QWebEngineView wired to history, console capture and timing."""

import json

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineScript,
    QWebEngineUrlRequestInterceptor,
    QWebEngineUrlRequestInfo,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

from . import urlutils

CONSOLE_HOOK_JS = """
(function () {
    window.__alfaConsole = [];
    function push(level, args) {
        try {
            var parts = [];
            for (var i = 0; i < args.length; i++) {
                var a = args[i];
                try { parts.push(typeof a === 'string' ? a : JSON.stringify(a)); }
                catch (e) { parts.push(String(a)); }
            }
            window.__alfaConsole.push({ level: level, text: parts.join(' ') });
            if (window.__alfaConsole.length > 500) window.__alfaConsole.shift();
        } catch (e) {}
    }
    ['log', 'info', 'warn', 'error', 'debug'].forEach(function (level) {
        var original = console[level] ? console[level].bind(console) : function () {};
        console[level] = function () {
            push(level, arguments);
            original.apply(console, arguments);
        };
    });
    window.addEventListener('error', function (e) {
        push('error', [e.message + ' (' + e.filename + ':' + e.lineno + ')']);
    });
    window.addEventListener('unhandledrejection', function (e) {
        push('error', ['Unhandled promise rejection: ' + e.reason]);
    });
})();
"""

NAVIGATION_TIMING_JS = """
JSON.stringify((function () {
    var entries = performance.getEntriesByType('navigation');
    if (!entries.length) return null;
    var nav = entries[0];
    return {
        dns: Math.max(0, nav.domainLookupEnd - nav.domainLookupStart),
        connect: Math.max(0, nav.connectEnd - nav.connectStart),
        tls: nav.secureConnectionStart > 0 ? Math.max(0, nav.connectEnd - nav.secureConnectionStart) : 0,
        ttfb: Math.max(0, nav.responseStart - nav.requestStart),
        download: Math.max(0, nav.responseEnd - nav.responseStart),
        domContentLoaded: Math.max(0, nav.domContentLoadedEventEnd - nav.startTime),
        load: nav.loadEventEnd > 0 ? Math.max(0, nav.loadEventEnd - nav.startTime) : -1
    };
})())
"""

SLOWEST_RESOURCES_JS = """
JSON.stringify((function () {
    var res = performance.getEntriesByType('resource').map(function (r) {
        return { url: r.name, duration: Math.round((r.duration + Number.EPSILON) * 10) / 10 };
    });
    res.sort(function (a, b) { return b.duration - a.duration; });
    return res.slice(0, 15);
})())
"""

RESOURCE_TYPE_NAMES = {
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMainFrame: "MainFrame",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeSubFrame: "SubFrame",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeStylesheet: "Stylesheet",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeScript: "Script",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeImage: "Image",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeFontResource: "Font",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMedia: "Media",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeXHR: "XHR",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeFetch: "Fetch",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeWebSocket: "WebSocket",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypePrefetch: "Prefetch",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypePing: "Ping",
    QWebEngineUrlRequestInfo.ResourceType.ResourceTypeUnknown: "Other",
}

NAVIGATION_TYPE_NAMES = {
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeLink: "Link",
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeTyped: "Typed",
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeFormSubmitted: "Form",
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeBackForward: "BackForward",
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeReload: "Reload",
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeRedirect: "Redirect",
    QWebEngineUrlRequestInfo.NavigationType.NavigationTypeOther: "Other",
}


def console_hook_script():
    script = QWebEngineScript()
    script.setName("alfa-console-hook")
    script.setSourceCode(CONSOLE_HOOK_JS)
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    script.setRunsOnSubFrames(True)
    return script


class RequestInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, request_log, parent=None):
        super().__init__(parent)
        self._log = request_log

    def interceptRequest(self, info):
        from .netlog import RequestRecord

        self._log.append(
            RequestRecord(
                url=info.requestUrl().toString(),
                method=bytes(info.requestMethod()).decode("utf-8", "replace") or "GET",
                resource_type=RESOURCE_TYPE_NAMES.get(
                    info.resourceType(), str(info.resourceType())
                ),
                navigation_type=NAVIGATION_TYPE_NAMES.get(
                    info.navigationType(), str(info.navigationType())
                ),
            )
        )


class BrowserTab(QWebEngineView):
    progress_changed = pyqtSignal(int)
    loading_changed = pyqtSignal(bool)
    console_captured = pyqtSignal(str)
    timing_captured = pyqtSignal(str)
    resources_captured = pyqtSignal(str)
    new_tab_requested = pyqtSignal(object, bool)

    def __init__(self, profile, history, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.history = history
        self._loading = False
        self._devtools_bound = False

        page = self.page()
        page.titleChanged.connect(self._on_title_changed)
        page.urlChanged.connect(self._on_url_changed)
        page.linkHovered.connect(self.linkHovered)
        self.loadProgress.connect(self.progress_changed)
        self.loadStarted.connect(self._on_load_started)
        self.loadFinished.connect(self._on_load_finished)

        self.setBackgroundColor(Qt.GlobalColor.white)

    def load_home(self):
        self.set_start_page()

    def set_start_page(self):
        from .startpage import START_PAGE_HTML

        self.page().setHtml(START_PAGE_HTML, QUrl(urlutils.HOME_PAGE))

    def load_url(self, text):
        url = urlutils.normalize_url(text)
        if url:
            if url == urlutils.HOME_PAGE:
                self.set_start_page()
            else:
                self.load(QUrl(url))

    def reload(self):
        self.triggerPageAction(QWebEnginePage.WebAction.Reload)

    def reload_bypass_cache(self):
        self.triggerPageAction(QWebEnginePage.WebAction.ReloadAndBypassCache)

    def stop(self):
        self.triggerPageAction(QWebEnginePage.WebAction.Stop)

    def back(self):
        self.triggerPageAction(QWebEnginePage.WebAction.Back)

    def forward(self):
        self.triggerPageAction(QWebEnginePage.WebAction.Forward)

    def view_source(self):
        self.triggerPageAction(QWebEnginePage.WebAction.ViewSource)

    def run_javascript(self, source, callback=None):
        if callback is None:
            self.page().runJavaScript(source)
        else:
            self.page().runJavaScript(source, callback)

    def collect_console(self):
        def done(raw):
            try:
                entries = json.loads(raw) if raw else []
            except (TypeError, ValueError):
                entries = []
            self.console_captured.emit(json.dumps(entries))

        self.run_javascript("JSON.stringify(window.__alfaConsole || [])", done)

    def collect_timing(self):
        self.run_javascript(NAVIGATION_TIMING_JS, lambda raw: self.timing_captured.emit(raw or "null"))
        self.run_javascript(SLOWEST_RESOURCES_JS, lambda raw: self.resources_captured.emit(raw or "[]"))

    def bind_devtools(self, devtools_page):
        self.page().setDevToolsPage(devtools_page)
        self._devtools_bound = True

    def unbind_devtools(self):
        self.page().setDevToolsPage(None)
        self._devtools_bound = False

    @property
    def devtools_bound(self):
        return self._devtools_bound

    def createWindow(self, kind):
        background = kind == QWebEnginePage.WebWindowType.BackgroundTab
        new_tab = BrowserTab(self.profile, self.history)
        self.new_tab_requested.emit(new_tab, background)
        return new_tab

    def _on_load_started(self):
        self._loading = True
        self.loading_changed.emit(True)

    def _on_load_finished(self, ok):
        self._loading = False
        self.loading_changed.emit(False)
        url = self.url().toString()
        if ok and url and not url.startswith(urlutils.HOME_PAGE) and not self.profile.isOffTheRecord():
            self.history.add(url, self.title())
        self.collect_console()
        self.collect_timing()

    def _on_title_changed(self, title):
        self.setWindowTitle(title)

    def _on_url_changed(self, url):
        pass
