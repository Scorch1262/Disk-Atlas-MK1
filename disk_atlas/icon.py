"""Programm-Symbol (im Code gezeichnet, keine Datei nötig)."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap

from .theme import AMBER, BG, TEAL, hsl

_RING = [
    # (Innenradius, Außenradius, [(Start°, Spanne°, Farbe), ...])
    (0.30, 0.55, [(0, 150, AMBER), (150, 110, TEAL), (260, 60, "#4f8cf0"), (320, 40, "#9a6bf0")]),
    (0.58, 0.80, [(0, 80, "#c98a00"), (80, 70, "#e0a21c"), (150, 70, "#17a496"), (220, 40, "#2f7de0"), (260, 100, "#7b50d0")]),
    (0.83, 1.00, [(0, 50, "#a67200"), (50, 30, "#c98a00"), (150, 45, "#128a7e"), (195, 25, "#17a496"), (260, 60, "#5a36b0")]),
]


def make_pixmap(size: int) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = size / 2.0
    rmax = size / 2.0 - size * 0.02
    p.setBrush(QColor(BG))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QRectF(c - rmax - size * 0.01, c - rmax - size * 0.01, 2 * rmax + size * 0.02, 2 * rmax + size * 0.02))
    gap = max(0.6, size * 0.012)
    for ri, ro, segs in _RING:
        r_in, r_out = ri * rmax, ro * rmax
        for start, span, col in segs:
            a0 = 90 - start
            sp = -(span - 2.2)
            a0 -= 1.1
            outer = QRectF(c - r_out, c - r_out, 2 * r_out, 2 * r_out)
            inner = QRectF(c - r_in, c - r_in, 2 * r_in, 2 * r_in)
            path = QPainterPath()
            path.arcMoveTo(outer, a0)
            path.arcTo(outer, a0, sp)
            path.arcTo(inner, a0 + sp, -sp)
            path.closeSubpath()
            p.setBrush(QColor(col))
            p.drawPath(path)
    p.setBrush(QColor(BG))
    r = rmax * 0.26
    p.drawEllipse(QRectF(c - r, c - r, 2 * r, 2 * r))
    p.end()
    return pm


def make_icon() -> QIcon:
    ic = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(make_pixmap(s))
    return ic
