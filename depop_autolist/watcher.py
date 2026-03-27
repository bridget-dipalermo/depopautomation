"""
Watches a folder for new photos and puts them on a queue for processing.
Uses a settle timer to avoid processing partially-written files (e.g. mid-AirDrop).
"""

import queue
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent
from watchdog.observers import Observer

SUPPORTED = {".heic", ".heif", ".jpg", ".jpeg", ".png"}
SETTLE_SECONDS = 10


class _Handler(FileSystemEventHandler):
    def __init__(self, q: queue.Queue, settle: float = SETTLE_SECONDS):
        self._q = q
        self._settle = settle
        self._timers: dict[str, threading.Timer] = {}
        self._lock = threading.Lock()

    def _schedule(self, path: str):
        with self._lock:
            if path in self._timers:
                self._timers[path].cancel()
            t = threading.Timer(self._settle, self._emit, args=(path,))
            self._timers[path] = t
            t.start()

    def _emit(self, path: str):
        with self._lock:
            self._timers.pop(path, None)
        p = Path(path)
        if p.suffix.lower() in SUPPORTED and p.exists():
            self._q.put(p)

    def on_created(self, event):
        if not event.is_directory:
            self._schedule(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._schedule(event.dest_path)


class PhotoWatcher:
    def __init__(self, watch_dir: Path, q: queue.Queue):
        self._dir = watch_dir
        self._q = q
        self._observer = Observer()
        self._handler = _Handler(q)

    def start(self):
        self._dir.mkdir(parents=True, exist_ok=True)
        self._observer.schedule(self._handler, str(self._dir), recursive=False)
        self._observer.start()
        print(f"Watching {self._dir} for new photos...")

    def stop(self):
        self._observer.stop()
        self._observer.join()
