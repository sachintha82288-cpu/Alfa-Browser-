"""In-memory network request log used by the debugger's Network panel."""

import threading
import time
from dataclasses import dataclass, field


@dataclass
class RequestRecord:
    url: str
    method: str = "GET"
    resource_type: str = "Other"
    navigation_type: str = "Other"
    started_at: float = field(default_factory=time.time)


class RequestLog:
    """Thread-safe bounded log of intercepted requests."""

    def __init__(self, capacity=5000):
        self._capacity = capacity
        self._records = []
        self._lock = threading.Lock()

    def append(self, record):
        with self._lock:
            self._records.append(record)
            if len(self._records) > self._capacity:
                del self._records[: len(self._records) - self._capacity]

    def records(self):
        with self._lock:
            return tuple(self._records)

    def filtered(self, text):
        needle = (text or "").lower()
        return tuple(r for r in self.records() if needle in r.url.lower())

    def clear(self):
        with self._lock:
            self._records.clear()

    def __len__(self):
        with self._lock:
            return len(self._records)
