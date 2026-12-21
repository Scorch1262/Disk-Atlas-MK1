"""Kleine Hilfsfunktionen (Formatierung, Dateimanager)."""
from __future__ import annotations

import os
import subprocess
import sys


def human_size(n: float) -> str:
    n = float(max(0, n))
    if n < 1024:
        return f"{int(n)} B"
    for unit in ("KB", "MB", "GB", "TB", "PB"):
        n /= 1024.0
        if n < 1024 or unit == "PB":
            if unit in ("KB", "MB"):
                txt = f"{n:.0f}" if n >= 100 else f"{n:.1f}"
            else:
                txt = f"{n:.2f}" if n < 100 else f"{n:.1f}"
            return f"{txt.replace('.', ',')} {unit}"
    return "0 B"


def human_int(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def human_duration(sec: float) -> str:
    sec = int(sec)
    if sec < 60:
        return f"{sec} s"
    m, s = divmod(sec, 60)
    if m < 60:
        return f"{m} min {s:02d} s"
    h, m = divmod(m, 60)
    return f"{h} h {m:02d} min"


def reveal_in_file_manager(path: str) -> None:
    """Zeigt Datei/Ordner im Explorer/Finder an (nur lesender Zugriff)."""
    try:
        if sys.platform.startswith("win"):
            if os.path.isdir(path):
                os.startfile(path)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        else:
            target = path if os.path.isdir(path) else os.path.dirname(path)
            subprocess.Popen(["xdg-open", target])
    except OSError:
        pass
