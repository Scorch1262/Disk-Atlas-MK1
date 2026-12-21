"""Sunburst-Diagramm (DaisyDisk-Stil): Ringe = Ordnertiefe, Winkel = Größe."""
from __future__ import annotations

import math
from bisect import bisect_right

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from . import theme
from .layout import Seg, compute_layout
from .model import DIR, FILE, FREE, HIDDEN, SMALL, Node
from .util import human_int, human_size

MAX_RINGS = 5


class _Item:
    __slots__ = ("seg", "path", "color")

    def __init__(self, seg, path, color):
        self.seg = seg
        self.path = path
        self.color = color


def seg_color(seg: Seg) -> QColor:
    if seg.other:
        return QColor("#262d36")
    node = seg.node
    if node.kind == FREE:
        return QColor("#1a212a")
    if node.kind == HIDDEN:
        return QColor("#2a2f36")
    h = seg.hue if seg.hue is not None else 210
    lvl = seg.level
    s = 0.60 - 0.05 * lvl
    l = 0.47 + 0.045 * lvl + (0.025 if seg.idx % 2 else 0.0)
    if node.kind == FILE:
        l += 0.03
        s -= 0.06
    elif node.kind == SMALL:
        s = 0.18
        l = 0.36 + 0.03 * lvl
    return theme.hsl(h, s, l)


class SunburstWidget(QWidget):
    drillRequested = Signal(object)      # Node (Ordner)
    upRequested = Signal()
    nodeSelected = Signal(object)        # Node
    nodeContext = Signal(object, QPoint)
    hoverChanged = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(380, 380)
        self.root: Node | None = None
        self.can_go_up = False
        self.selected: Node | None = None
        self.levels: list[list[Seg]] = [[] for _ in range(MAX_RINGS)]
        self._items: list[list[_Item]] = [[] for _ in range(MAX_RINGS)]
        self._starts: list[list[float]] = [[] for _ in range(MAX_RINGS)]
        self._lvl0_colors: dict[int, QColor] = {}
        self._hover: _Item | None = None
        self._center_hover = False
        self._geom = (0.0, 0.0, 1.0, 1.0, 1.0, 1)
        self._t = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(340)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)

    # ------------------------------------------------------------------ API
    def set_root(self, node: Node | None, can_go_up: bool = False, animate: bool = True) -> None:
        self.root = node
        self.can_go_up = can_go_up
        self._hover = None
        self._center_hover = False
        self.relayout()
        if animate and node is not None:
            self._anim.stop()
            self._t = 0.0
            self._anim.start()
        else:
            self._t = 1.0
        self.update()

    def relayout(self) -> None:
        self.levels = compute_layout(self.root, MAX_RINGS) if self.root else [[] for _ in range(MAX_RINGS)]
        self._lvl0_colors = {}
        for s in self.levels[0]:
            if s.node is not None:
                self._lvl0_colors[id(s.node)] = seg_color(s)
        self._rebuild()
        self.update()

    def set_selected(self, node: Node | None) -> None:
        if self.selected is not node:
            self.selected = node
            self.update()

    def color_of(self, node: Node) -> QColor:
        return self._lvl0_colors.get(id(node), QColor("#262d36"))

    # ------------------------------------------------------------- Geometrie
    def _calc_geom(self):
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        big_r = max(60.0, min(w, h) / 2.0 - 10)
        r0 = big_r * 0.26
        used = max(3, max((i + 1 for i, lv in enumerate(self.levels) if lv), default=1))
        rw = (big_r - r0) / used
        self._geom = (cx, cy, r0, rw, big_r, used)

    def _rebuild(self) -> None:
        self._calc_geom()
        cx, cy, r0, rw, _, _ = self._geom
        gap = 1.0
        self._items = []
        self._starts = []
        for lvl, segs in enumerate(self.levels):
            items = []
            ri = r0 + lvl * rw + gap
            ro = r0 + (lvl + 1) * rw - gap
            outer = QRectF(cx - ro, cy - ro, 2 * ro, 2 * ro)
            inner = QRectF(cx - ri, cy - ri, 2 * ri, 2 * ri)
            for s in segs:
                span = -(s.a1 - s.a0)
                start = 90.0 - s.a0
                path = QPainterPath()
                path.arcMoveTo(outer, start)
                path.arcTo(outer, start, span)
                path.arcTo(inner, start + span, -span)
                path.closeSubpath()
                items.append(_Item(s, path, seg_color(s)))
            self._items.append(items)
            self._starts.append([s.a0 for s in segs])

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._rebuild()

    def _on_anim(self, v):
        self._t = float(v)
        self.update()

    # ------------------------------------------------------------- Hit-Test
    def _hit(self, pos: QPointF):
        cx, cy, r0, rw, big_r, used = self._geom
        dx, dy = pos.x() - cx, pos.y() - cy
        r = math.hypot(dx, dy)
        if r < r0 - 2:
            return "center"
        lvl = int((r - r0) // rw)
        if lvl < 0 or lvl >= used or r > big_r:
            return None
        ang = math.degrees(math.atan2(dx, -dy)) % 360.0
        starts = self._starts[lvl] if lvl < len(self._starts) else []
        i = bisect_right(starts, ang) - 1
        if i < 0:
            return None
        it = self._items[lvl][i]
        if it.seg.a0 <= ang < it.seg.a1:
            return it
        return None

    def mouseMoveEvent(self, e):
        hit = self._hit(e.position())
        center = hit == "center"
        item = hit if isinstance(hit, _Item) else None
        if item is not self._hover or center != self._center_hover:
            self._hover = item
            self._center_hover = center
            self.hoverChanged.emit(item.seg.node if item else None)
            clickable = center and self.can_go_up
            if item is not None and item.seg.node is not None and item.seg.node.kind == DIR:
                clickable = True
            elif item is not None and item.seg.node is not None and item.seg.node.is_real:
                clickable = True
            self.setCursor(Qt.PointingHandCursor if clickable else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, e):
        self._hover = None
        self._center_hover = False
        self.hoverChanged.emit(None)
        self.update()

    def mousePressEvent(self, e):
        hit = self._hit(e.position())
        if hit == "center":
            if e.button() == Qt.LeftButton and self.can_go_up:
                self.upRequested.emit()
            return
        if not isinstance(hit, _Item) or hit.seg.node is None:
            return
        node = hit.seg.node
        if e.button() == Qt.RightButton:
            self.nodeSelected.emit(node)
            self.nodeContext.emit(node, e.globalPosition().toPoint())
        elif e.button() == Qt.LeftButton:
            if node.kind == DIR:
                self.drillRequested.emit(node)
            else:
                self.nodeSelected.emit(node)

    # ------------------------------------------------------------- Zeichnen
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy, r0, rw, big_r, used = self._geom
        if self.root is None:
            return
        if self.root.size <= 0:
            p.setPen(QColor(theme.MUTED))
            p.drawText(self.rect(), Qt.AlignCenter, "Dieser Ordner ist leer.")
            return
        t = self._t
        p.save()
        if t < 1.0:
            p.setOpacity(max(0.0, t))
            sc = 0.82 + 0.18 * t
            p.translate(cx, cy)
            p.scale(sc, sc)
            p.translate(-cx, -cy)
        bg = QColor(theme.BG)
        for lvl_items in self._items:
            for it in lvl_items:
                s = it.seg
                col = it.color
                hovered = it is self._hover
                if hovered:
                    col = col.lighter(130)
                node = s.node
                if node is not None and node.kind == FREE:
                    p.setPen(QPen(QColor("#2d3642"), 1))
                    p.setBrush(QBrush(col))
                    p.drawPath(it.path)
                    p.setBrush(QBrush(QColor("#2d3642"), Qt.BDiagPattern))
                    p.drawPath(it.path)
                    continue
                if node is not None and node.kind == HIDDEN:
                    p.setPen(QPen(bg, 1))
                    p.setBrush(QBrush(col))
                    p.drawPath(it.path)
                    p.setBrush(QBrush(QColor("#3a424d"), Qt.CrossPattern))
                    p.drawPath(it.path)
                    continue
                p.setPen(QPen(bg, 1.2))
                p.setBrush(QBrush(col))
                p.drawPath(it.path)
        # Auswahl / Hover-Rahmen
        if self.selected is not None:
            for lvl_items in self._items:
                for it in lvl_items:
                    if it.seg.node is self.selected:
                        p.setBrush(Qt.NoBrush)
                        p.setPen(QPen(QColor(theme.AMBER), 2.4))
                        p.drawPath(it.path)
        if self._hover is not None:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(theme.TEXT), 1.6))
            p.drawPath(self._hover.path)
        p.restore()
        self._paint_center(p, cx, cy, r0)

    def _paint_center(self, p: QPainter, cx: float, cy: float, r0: float) -> None:
        rr = r0 - 3
        ring_col = QColor(theme.AMBER) if (self._center_hover and self.can_go_up) else QColor(theme.BORDER)
        p.setBrush(QColor(theme.PANEL))
        p.setPen(QPen(ring_col, 1.6))
        p.drawEllipse(QPointF(cx, cy), rr, rr)

        hover = self._hover.seg if self._hover else None
        node = hover.node if hover else None
        if hover is not None and hover.other:
            kicker = "KLEINERE OBJEKTE"
            name = "Zusammengefasst"
            size = hover.size
            sub = f"{self._share(size)}"
        elif node is not None:
            kicker = {DIR: "ORDNER", FILE: "DATEI", SMALL: "KLEINE DATEIEN", FREE: "FREI", HIDDEN: "NICHT ERFASST"}[node.kind]
            name = node.name
            size = node.size
            if node.kind == DIR:
                sub = f"{self._share(size)} · {human_int(node.count)} Dateien"
            else:
                sub = self._share(size)
        elif self._center_hover and self.can_go_up:
            kicker = "ZURÜCK"
            name = "Eine Ebene höher"
            size = None
            sub = "Klick auf die Mitte"
        else:
            kicker = "ORDNER"
            name = self.root.name if self.root else ""
            size = self.root.size if self.root else 0
            sub = f"{human_int(self.root.count)} Dateien" if self.root else ""

        w = rr * 1.7
        x = cx - w / 2
        f_k = QFont(theme.FONT_FAMILY, 8)
        f_k.setLetterSpacing(QFont.AbsoluteSpacing, 1.6)
        f_k.setBold(True)
        f_n = QFont(theme.FONT_FAMILY, 10)
        f_n.setBold(True)
        f_s = QFont(theme.FONT_FAMILY, max(13, int(rr / 5.2)))
        f_s.setBold(True)
        f_m = QFont(theme.FONT_FAMILY, 9)

        fm_k, fm_n, fm_s, fm_m = QFontMetrics(f_k), QFontMetrics(f_n), QFontMetrics(f_s), QFontMetrics(f_m)
        lines = [(kicker, f_k, fm_k, theme.AMBER)]
        # Name ggf. in zwei Zeilen
        name_lines = self._wrap(name, fm_n, w, 2)
        for ln in name_lines:
            lines.append((ln, f_n, fm_n, theme.TEXT))
        if size is not None:
            lines.append((human_size(size), f_s, fm_s, theme.TEAL))
        if sub:
            lines.append((fm_m.elidedText(sub, Qt.ElideRight, int(w)), f_m, fm_m, theme.MUTED))
        total_h = sum(fm.height() for _, _, fm, _ in lines) + 2 * (len(lines) - 1)
        y = cy - total_h / 2
        for text, font, fm, color in lines:
            p.setFont(font)
            p.setPen(QColor(color))
            p.drawText(QRectF(x, y, w, fm.height()), Qt.AlignHCenter | Qt.AlignVCenter, text)
            y += fm.height() + 2

    def _share(self, size: int) -> str:
        if not self.root or self.root.size <= 0:
            return ""
        pct = 100.0 * size / self.root.size
        return f"{pct:.1f} %".replace(".", ",")

    @staticmethod
    def _wrap(text: str, fm: QFontMetrics, width: float, max_lines: int) -> list[str]:
        if fm.horizontalAdvance(text) <= width:
            return [text]
        words = text.replace("_", "_ ").replace("-", "- ").split(" ")
        lines, cur = [], ""
        for wd in words:
            test = cur + (" " if cur and not cur.endswith(("_", "-")) else "") + wd
            if fm.horizontalAdvance(test) <= width or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = wd
        lines.append(cur)
        if len(lines) > max_lines:
            rest = " ".join(lines[max_lines - 1:])
            lines = lines[:max_lines - 1] + [rest]
        return [fm.elidedText(ln, Qt.ElideMiddle, int(width)) for ln in lines]
