"""Paralleler, rein lesender Verzeichnis-Scanner.

Dateien unterhalb von SMALL_LIMIT werden pro Ordner zu einem Sammelposten
zusammengefasst. Das spart bei Millionen Dateien sehr viel Speicher und
ändert die Ordnergrößen nicht.
"""
from __future__ import annotations

import os
import queue
import threading
import time

from .model import DIR, FILE, SMALL, Node, finalize

SMALL_LIMIT = 256 * 1024  # Bytes
_WIN = os.name == "nt"
_IO_REPARSE_TAG_MOUNT_POINT = 0xA0000003  # NTFS-Junction


class Scanner:
    def __init__(self, path: str, threads: int | None = None,
                 small_limit: int = SMALL_LIMIT, allocated: bool = True):
        self.path = os.path.abspath(path)
        self.root = Node(self.path, DIR)
        self.threads = threads or min(16, (os.cpu_count() or 4) * 2)
        self.small_limit = small_limit
        self.allocated = allocated
        self.files = 0
        self.dirs = 0
        self.bytes = 0
        self.errors = 0
        self.current = self.path
        self.finished = False
        self.cancelled = False
        self.error: str | None = None
        self.started = 0.0
        self.elapsed = 0.0
        self._cancel = threading.Event()
        self._q: queue.Queue = queue.Queue()
        self._root_dev = None

    # ------------------------------------------------------------------
    def cancel(self) -> None:
        self._cancel.set()

    def _size_of(self, st) -> int:
        if self.allocated:
            blocks = getattr(st, "st_blocks", None)
            if blocks is not None:
                return blocks * 512
        return st.st_size

    def _worker(self) -> None:
        q = self._q
        while True:
            item = q.get()
            try:
                if item is None:
                    return
                if not self._cancel.is_set():
                    self._scan_dir(*item)
            except Exception:  # pragma: no cover - Schutz gegen Einzelfehler
                self.errors += 1
            finally:
                q.task_done()

    def _scan_dir(self, node: Node, path: str) -> None:
        self.current = path
        small_bytes = 0
        small_n = 0
        limit = self.small_limit
        children = node.children
        try:
            it = os.scandir(path)
        except OSError:
            self.errors += 1
            return
        with it:
            while True:
                try:
                    e = next(it)
                except StopIteration:
                    break
                except OSError:
                    self.errors += 1
                    break
                try:
                    if e.is_symlink():
                        continue
                    if e.is_dir(follow_symlinks=False):
                        st = e.stat(follow_symlinks=False)
                        if _WIN:
                            if getattr(st, "st_reparse_tag", 0) == _IO_REPARSE_TAG_MOUNT_POINT:
                                continue
                        elif self._root_dev is not None and st.st_dev != self._root_dev:
                            continue  # keine anderen Laufwerke/Mounts betreten
                        child = Node(e.name, DIR, parent=node)
                        children.append(child)
                        self.dirs += 1
                        self._q.put((child, e.path))
                    else:
                        st = e.stat(follow_symlinks=False)
                        size = self._size_of(st)
                        self.files += 1
                        self.bytes += size
                        if size >= limit and size > 0:
                            children.append(Node(e.name, FILE, size, node))
                        else:
                            small_bytes += size
                            small_n += 1
                except OSError:
                    self.errors += 1
        if small_n:
            s = Node(f"{small_n} kleine Dateien", SMALL, small_bytes, node)
            s.count = small_n
            children.append(s)

    # ------------------------------------------------------------------
    def run(self) -> Node:
        """Blockierend; in einem eigenen Thread aufrufen."""
        self.started = time.time()
        try:
            if not os.path.isdir(self.path):
                raise NotADirectoryError(self.path)
            if not _WIN:
                self._root_dev = os.stat(self.path).st_dev
            self._q.put((self.root, self.path))
            workers = [threading.Thread(target=self._worker, daemon=True)
                       for _ in range(self.threads)]
            for w in workers:
                w.start()
            self._q.join()
            for _ in workers:
                self._q.put(None)
            for w in workers:
                w.join()
            self.cancelled = self._cancel.is_set()
            if not self.cancelled:
                finalize(self.root)
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
        finally:
            self.elapsed = time.time() - self.started
            self.finished = True
        return self.root
