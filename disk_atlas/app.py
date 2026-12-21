"""Hauptfenster, Seiten und Programmstart."""
from __future__ import annotations

import os
import sys
import threading
import time

from PySide6.QtCore import QPoint, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QFileDialog, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMenu,
                               QMessageBox, QPushButton, QSizePolicy, QStackedWidget, QStyledItemDelegate,
                               QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import APP_NAME, __version__, theme
from .demo import build_demo
from .icon import make_icon, make_pixmap
from .model import DIR, FILE, FREE, HIDDEN, SMALL, Node, find_child, remove_node, top_files
from .scanner import Scanner
from .sunburst import SunburstWidget
from .util import human_duration, human_int, human_size, reveal_in_file_manager
from .volumes import VolumeInfo, list_volumes, match_volume

TREE_LIMIT = 2000


def _label(text="", name=None, wrap=False) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def _button(text, accent=False, danger=False, crumb=None) -> QPushButton:
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    if accent:
        b.setProperty("accent", True)
    if danger:
        b.setProperty("danger", True)
    if crumb is not None:
        b.setProperty("crumb", crumb)
    return b


# =====================================================================
# Startseite
# =====================================================================
class UsageBar(QWidget):
    def __init__(self, used: int, total: int):
        super().__init__()
        self.frac = (used / total) if total else 0.0
        self.setFixedHeight(8)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.BORDER))
        p.drawRoundedRect(r, 4, 4)
        col = QColor(theme.AMBER if self.frac < 0.9 else theme.DANGER)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(0, 0, max(8.0, r.width() * self.frac), r.height()), 4, 4)


class VolumeCard(QFrame):
    clicked = Signal(str)

    def __init__(self, vol: VolumeInfo):
        super().__init__()
        self.setObjectName("card")
        self.setCursor(Qt.PointingHandCursor)
        self.path = vol.path
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        title = vol.name if vol.name and vol.name != vol.path else "Laufwerk"
        lay.addWidget(_label(title.upper(), "kicker"))
        lay.addWidget(_label(vol.path, "h2"))
        sub = f"{vol.fs}" if vol.fs else ""
        if sub:
            lay.addWidget(_label(sub, "muted"))
        lay.addSpacing(4)
        lay.addWidget(UsageBar(vol.used, vol.total))
        lay.addWidget(_label(f"{human_size(vol.free)} frei von {human_size(vol.total)}", "muted"))
        lay.addSpacing(4)
        btn = _button("Scannen", accent=True)
        btn.clicked.connect(lambda: self.clicked.emit(self.path))
        lay.addWidget(btn)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.path)


class DropZone(QFrame):
    folderChosen = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("drop")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        txt = QVBoxLayout()
        txt.addWidget(_label("ORDNER ODER LAUFWERK HIER HINEINZIEHEN", "kicker"))
        txt.addWidget(_label("Oder einen beliebigen Ordner auswählen, z. B. einen Projekt- oder Benutzerordner.", "muted"))
        lay.addLayout(txt, 1)
        b = _button("Ordner auswählen …")
        b.clicked.connect(self.pick)
        lay.addWidget(b)

    def pick(self):
        d = QFileDialog.getExistingDirectory(self, "Ordner zum Scannen auswählen")
        if d:
            self.folderChosen.emit(d)

    def set_active(self, on: bool):
        self.setProperty("active", on)
        self.style().unpolish(self)
        self.style().polish(self)


class StartPage(QWidget):
    scanRequested = Signal(str)

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(48, 36, 48, 28)
        outer.setSpacing(6)
        outer.addWidget(_label("SPEICHERPLATZ-ANALYSE", "kicker"))
        outer.addWidget(_label("Wo ist der Platz geblieben?", "title"))
        outer.addWidget(_label("Laufwerk scannen und als Ringdiagramm erkunden – Ringe zeigen die Ordnertiefe, "
                               "Segmente die Größe. Das Programm liest nur; gelöscht wird ausschließlich auf "
                               "ausdrücklichen Befehl und nur in den Papierkorb.", "muted", wrap=True))
        outer.addSpacing(18)
        outer.addWidget(_label("LAUFWERKE", "kicker"))
        self.grid = QGridLayout()
        self.grid.setSpacing(14)
        outer.addLayout(self.grid)
        outer.addSpacing(8)
        self.drop = DropZone()
        self.drop.folderChosen.connect(self.scanRequested)
        outer.addWidget(self.drop)
        outer.addStretch(1)

    def refresh(self):
        while self.grid.count():
            it = self.grid.takeAt(0)
            wd = it.widget()
            if wd is not None:
                wd.hide()
                wd.setParent(None)
                wd.deleteLater()
        vols = list_volumes()
        for i, v in enumerate(vols):
            card = VolumeCard(v)
            card.clicked.connect(self.scanRequested)
            self.grid.addWidget(card, i // 3, i % 3)
        for c in range(3):
            self.grid.setColumnStretch(c, 1)

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()


# =====================================================================
# Scan-Seite
# =====================================================================
class Spinner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(170, 170)
        self._a = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._timer.start(30)

    def stop(self):
        self._timer.stop()

    def _tick(self):
        self._a = (self._a + 4.5) % 360
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.width() / 2
        colors = [theme.AMBER, theme.TEAL, "#4f8cf0"]
        for i, col in enumerate(colors):
            r = 30 + i * 22
            rect = QRectF(c - r, c - r, 2 * r, 2 * r)
            base = QPen(QColor(theme.BORDER), 6)
            p.setPen(base)
            p.drawEllipse(rect)
            pen = QPen(QColor(col), 6)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            start = int((90 - self._a * (1 + i * 0.5) * (1 if i % 2 == 0 else -1)) * 16)
            p.drawArc(rect, start, -int((70 + 40 * i) * 16))


class ScanPage(QWidget):
    cancelRequested = Signal()

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(10)
        self.spinner = Spinner()
        lay.addWidget(self.spinner, 0, Qt.AlignHCenter)
        self.kicker = _label("SCAN LÄUFT", "kicker")
        self.kicker.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.kicker)
        self.path_lbl = _label("", "h2")
        self.path_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.path_lbl)
        self.size_lbl = _label("0 B", "big")
        self.size_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.size_lbl)
        self.stat_lbl = _label("", "muted")
        self.stat_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.stat_lbl)
        self.cur_lbl = _label("", "muted")
        self.cur_lbl.setAlignment(Qt.AlignCenter)
        self.cur_lbl.setFixedWidth(720)
        lay.addWidget(self.cur_lbl, 0, Qt.AlignHCenter)
        lay.addSpacing(10)
        b = _button("Abbrechen")
        b.clicked.connect(self.cancelRequested)
        lay.addWidget(b, 0, Qt.AlignHCenter)

    def begin(self, path: str):
        self.path_lbl.setText(path)
        self.spinner.start()

    def end(self):
        self.spinner.stop()

    def update_stats(self, sc: Scanner):
        self.size_lbl.setText(human_size(sc.bytes))
        el = time.time() - sc.started
        self.stat_lbl.setText(f"{human_int(sc.files)} Dateien · {human_int(sc.dirs)} Ordner · "
                              f"{human_int(sc.errors)} nicht lesbar · {human_duration(el)}")
        fm = QFontMetrics(self.cur_lbl.font())
        self.cur_lbl.setText(fm.elidedText(sc.current, Qt.ElideMiddle, 700))


# =====================================================================
# Ergebnis-Seite
# =====================================================================
class BarDelegate(QStyledItemDelegate):
    """Zeichnet in der Spalte 'Anteil' einen Balken in der Diagrammfarbe."""

    def paint(self, painter, option, index):
        frac = index.data(Qt.UserRole + 1)
        col = index.data(Qt.UserRole + 2)
        super().paint(painter, option, index)
        if frac is None:
            return
        r = option.rect.adjusted(6, 0, -6, 0)
        bar_h = 4
        y = r.bottom() - bar_h - 3
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.BORDER))
        painter.drawRoundedRect(QRectF(r.left(), y, r.width(), bar_h), 2, 2)
        painter.setBrush(QColor(col or theme.AMBER))
        painter.drawRoundedRect(QRectF(r.left(), y, max(2.0, r.width() * float(frac)), bar_h), 2, 2)
        painter.restore()


class Breadcrumb(QWidget):
    clicked = Signal(object)

    def __init__(self):
        super().__init__()
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(0)

    def set_chain(self, chain: list[Node]):
        while self.lay.count():
            it = self.lay.takeAt(0)
            wd = it.widget()
            if wd is not None:
                wd.hide()
                wd.setParent(None)
                wd.deleteLater()
        shown = chain
        if len(chain) > 5:
            shown = [chain[0], None] + chain[-3:]
        for i, n in enumerate(shown):
            if n is None:
                self.lay.addWidget(_label("…", "muted"))
            else:
                last = n is chain[-1]
                name = n.name if n.parent is not None else n.name
                name = name if len(name) <= 28 else name[:26] + "…"
                b = _button(name, crumb="current" if last else True)
                b.clicked.connect(lambda _=False, node=n: self.clicked.emit(node))
                self.lay.addWidget(b)
            if i < len(shown) - 1:
                self.lay.addWidget(_label("›", "muted"))
        self.lay.addStretch(1)


class ResultPage(QWidget):
    rescanRequested = Signal()

    def __init__(self):
        super().__init__()
        self.root: Node | None = None
        self.view: Node | None = None
        self.selected: Node | None = None
        self.demo = False
        self.collected: list[Node] = []
        self._kids: list[Node] = []
        self._top: list[Node] = []

        h = QHBoxLayout(self)
        h.setContentsMargins(18, 14, 18, 8)
        h.setSpacing(16)

        left = QVBoxLayout()
        self.crumbs = Breadcrumb()
        self.crumbs.clicked.connect(self.set_view)
        left.addWidget(self.crumbs)
        self.chart = SunburstWidget()
        self.chart.drillRequested.connect(self.set_view)
        self.chart.upRequested.connect(self.go_up)
        self.chart.nodeSelected.connect(self._chart_selected)
        self.chart.nodeContext.connect(self.show_menu)
        left.addWidget(self.chart, 1)
        hint = _label("Klick auf Segment: hineinzoomen   ·   Mitte: eine Ebene höher   ·   Rechtsklick: Menü", "muted")
        hint.setAlignment(Qt.AlignCenter)
        left.addWidget(hint)
        h.addLayout(left, 1)

        right = QVBoxLayout()
        self.tabs = QTabWidget()
        self.tabs.setFixedWidth(470)
        self.tabs.addTab(self._build_content_tab(), "INHALT")
        self.tabs.addTab(self._build_top_tab(), "GRÖSSTE DATEIEN")
        self.tabs.addTab(self._build_collector_tab(), "SAMMELFACH")
        right.addWidget(self.tabs, 1)
        bar = QHBoxLayout()
        self.btn_sel_add = _button("Zum Sammelfach")
        self.btn_sel_add.clicked.connect(lambda: self.selected and self.add_to_collector(self.selected))
        self.btn_sel_show = _button("Im Explorer zeigen")
        self.btn_sel_show.clicked.connect(lambda: self.selected and reveal_in_file_manager(self.selected.fs_path()))
        bar.addWidget(self.btn_sel_add)
        bar.addWidget(self.btn_sel_show)
        right.addLayout(bar)
        h.addLayout(right)
        self._update_buttons()

    # ----------------------------------------------------------- Tabs
    def _make_tree(self, headers, widths):
        t = QTreeWidget()
        t.setColumnCount(len(headers))
        t.setHeaderLabels(headers)
        t.setRootIsDecorated(False)
        t.setUniformRowHeights(True)
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setContextMenuPolicy(Qt.CustomContextMenu)
        hd = t.header()
        hd.setStretchLastSection(False)
        hd.setSectionResizeMode(0, QHeaderView.Stretch)
        for i, w in enumerate(widths, start=1):
            hd.setSectionResizeMode(i, QHeaderView.Fixed)
            t.setColumnWidth(i, w)
        return t

    def _build_content_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Im aktuellen Ordner filtern …")
        self.filter.textChanged.connect(self._apply_filter)
        lay.addWidget(self.filter)
        self.tree = self._make_tree(["NAME", "GRÖSSE", "ANTEIL"], [88, 96])
        self.tree.setItemDelegateForColumn(2, BarDelegate(self.tree))
        self.tree.itemSelectionChanged.connect(self._tree_selected)
        self.tree.itemDoubleClicked.connect(self._tree_double)
        self.tree.customContextMenuRequested.connect(lambda pos: self._tree_menu(self.tree, self._kids, pos))
        lay.addWidget(self.tree, 1)
        return w

    def _build_top_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        self.top_tree = self._make_tree(["DATEI", "GRÖSSE"], [96])
        self.top_tree.itemSelectionChanged.connect(self._top_selected)
        self.top_tree.itemDoubleClicked.connect(self._top_double)
        self.top_tree.customContextMenuRequested.connect(lambda pos: self._tree_menu(self.top_tree, self._top, pos))
        lay.addWidget(self.top_tree, 1)
        lay.addWidget(_label("Doppelklick springt in den Ordner der Datei.", "muted"))
        return w

    def _build_collector_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.addWidget(_label("Gesammelte Objekte werden erst nach Bestätigung in den Papierkorb verschoben.", "muted", wrap=True))
        self.coll_tree = self._make_tree(["OBJEKT", "GRÖSSE"], [96])
        self.coll_tree.itemDoubleClicked.connect(lambda it, c: self._coll_goto(it))
        lay.addWidget(self.coll_tree, 1)
        self.coll_sum = _label("Sammelfach ist leer", "h2")
        lay.addWidget(self.coll_sum)
        row = QHBoxLayout()
        self.btn_coll_remove = _button("Entfernen")
        self.btn_coll_remove.clicked.connect(self._coll_remove_sel)
        self.btn_coll_clear = _button("Leeren")
        self.btn_coll_clear.clicked.connect(self._coll_clear)
        row.addWidget(self.btn_coll_remove)
        row.addWidget(self.btn_coll_clear)
        row.addStretch(1)
        lay.addLayout(row)
        self.btn_delete = _button("In den Papierkorb verschieben", danger=True)
        self.btn_delete.clicked.connect(self.delete_collected)
        lay.addWidget(self.btn_delete)
        self._refresh_collector()
        return w

    # ------------------------------------------------------ Laden/Navigation
    def load(self, root: Node, demo: bool = False):
        self.root = root
        self.demo = demo
        self.collected = []
        self.selected = None
        self._top = top_files(root, 200)
        self._fill_top()
        self._refresh_collector()
        self.filter.clear()
        self.set_view(root, animate=True)

    def set_view(self, node: Node, animate: bool = True):
        if node is None or node.kind != DIR or self.root is None:
            return
        self.view = node
        self.selected = None
        self.chart.selected = None
        chain = [node] + list(node.ancestors())
        chain.reverse()
        self.crumbs.set_chain(chain)
        self.chart.set_root(node, can_go_up=node is not self.root, animate=animate)
        self._fill_tree()
        self._update_buttons()

    def go_up(self):
        if self.view is not None and self.view.parent is not None and self.view is not self.root:
            self.set_view(self.view.parent)

    def refresh_all(self):
        """Nach Änderungen (Löschen) alles neu aufbauen."""
        if self.root is None:
            return
        if self.view is None or not self.view.is_inside(self.root):
            self.view = self.root
        self._top = top_files(self.root, 200)
        self._fill_top()
        self.set_view(self.view, animate=False)

    # ----------------------------------------------------------- Inhalt-Tab
    def _node_icon_text(self, c: Node) -> str:
        return {DIR: "▸ ", FILE: "", SMALL: "", FREE: "", HIDDEN: ""}[c.kind] + c.name

    def _fill_tree(self):
        t = self.tree
        t.blockSignals(True)
        t.clear()
        v = self.view
        kids = list(v.children or [])
        self._kids = kids[:TREE_LIMIT]
        total = max(1, v.size)
        for i, c in enumerate(self._kids):
            frac = c.size / total
            it = QTreeWidgetItem([self._node_icon_text(c), human_size(c.size), f"{frac * 100:.1f} %".replace(".", ",")])
            it.setData(0, Qt.UserRole, i)
            it.setData(2, Qt.UserRole + 1, frac)
            col = self.chart.color_of(c)
            it.setData(2, Qt.UserRole + 2, col.name())
            it.setForeground(0, QColor(theme.TEXT if c.is_real else theme.MUTED))
            if c.kind == DIR:
                it.setForeground(0, QColor(theme.TEXT))
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            it.setTextAlignment(2, Qt.AlignRight | Qt.AlignTop)
            it.setToolTip(0, c.path() if c.is_real else c.name)
            it.setSizeHint(0, QSize(10, 30))
            t.addTopLevelItem(it)
        if len(kids) > TREE_LIMIT:
            more = QTreeWidgetItem([f"… {human_int(len(kids) - TREE_LIMIT)} weitere Objekte"])
            more.setForeground(0, QColor(theme.MUTED))
            more.setFlags(Qt.NoItemFlags)
            t.addTopLevelItem(more)
        t.blockSignals(False)
        self._apply_filter(self.filter.text())

    def _apply_filter(self, text: str):
        text = text.strip().lower()
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            idx = it.data(0, Qt.UserRole)
            if idx is None:
                it.setHidden(bool(text))
                continue
            it.setHidden(bool(text) and text not in self._kids[idx].name.lower())

    def _tree_selected(self):
        its = self.tree.selectedItems()
        if not its:
            return
        idx = its[0].data(0, Qt.UserRole)
        if idx is None:
            return
        self._set_selected(self._kids[idx], from_tree=True)

    def _tree_double(self, it, col):
        idx = it.data(0, Qt.UserRole)
        if idx is None:
            return
        n = self._kids[idx]
        if n.kind == DIR:
            self.set_view(n)

    def _chart_selected(self, node: Node):
        self._set_selected(node, from_chart=True)

    def _set_selected(self, node: Node | None, from_tree=False, from_chart=False):
        self.selected = node
        self.chart.set_selected(node)
        if not from_tree and node is not None and node in self._kids:
            self.tree.blockSignals(True)
            for i in range(self.tree.topLevelItemCount()):
                it = self.tree.topLevelItem(i)
                if it.data(0, Qt.UserRole) == self._kids.index(node):
                    self.tree.setCurrentItem(it)
                    self.tree.scrollToItem(it)
            self.tree.blockSignals(False)
        self._update_buttons()

    def _update_buttons(self):
        n = self.selected
        self.btn_sel_add.setEnabled(bool(n and n.is_real and n.parent is not None))
        self.btn_sel_show.setEnabled(bool(n and n.kind in (FILE, DIR, SMALL)) and not self.demo)

    # ------------------------------------------------------ Größte Dateien
    def _fill_top(self):
        t = self.top_tree
        t.clear()
        for i, f in enumerate(self._top):
            it = QTreeWidgetItem([f.name, human_size(f.size)])
            it.setData(0, Qt.UserRole, i)
            it.setToolTip(0, f.path())
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            it.setSizeHint(0, QSize(10, 30))
            t.addTopLevelItem(it)

    def _top_selected(self):
        its = self.top_tree.selectedItems()
        if its:
            self.selected = self._top[its[0].data(0, Qt.UserRole)]
            self._update_buttons()

    def _top_double(self, it, col):
        f = self._top[it.data(0, Qt.UserRole)]
        self.goto_node(f)

    def goto_node(self, node: Node):
        """Springt in den Ordner des Knotens und markiert ihn."""
        if node.parent is None or not node.is_inside(self.root):
            return
        self.set_view(node.parent, animate=True)
        self.tabs.setCurrentIndex(0)
        self._set_selected(node)

    # ----------------------------------------------------------- Kontextmenü
    def _tree_menu(self, tree, nodes, pos):
        it = tree.itemAt(pos)
        if it is None or it.data(0, Qt.UserRole) is None:
            return
        self.show_menu(nodes[it.data(0, Qt.UserRole)], tree.viewport().mapToGlobal(pos))

    def show_menu(self, node: Node, global_pos: QPoint):
        if node.kind in (FREE, HIDDEN):
            return
        m = QMenu(self)
        if node.kind == DIR:
            m.addAction("Hineinzoomen", lambda: self.set_view(node))
        else:
            m.addAction("Im Ordner anzeigen", lambda: self.goto_node(node))
        if not self.demo:
            m.addAction("Im Explorer anzeigen", lambda: reveal_in_file_manager(node.fs_path()))
            m.addAction("Pfad kopieren", lambda: QApplication.clipboard().setText(node.fs_path()))
        if node.is_real and node.parent is not None:
            m.addSeparator()
            m.addAction("Zum Sammelfach hinzufügen", lambda: self.add_to_collector(node))
        m.exec(global_pos)

    # ------------------------------------------------------------ Sammelfach
    def add_to_collector(self, node: Node):
        if not node.is_real or node.parent is None:
            return
        if any(node.is_inside(c) for c in self.collected):
            return  # liegt bereits in einem gesammelten Ordner
        self.collected = [c for c in self.collected if not c.is_inside(node)]
        self.collected.append(node)
        self._refresh_collector()
        self.tabs.setTabText(2, f"SAMMELFACH ({len(self.collected)})")

    def _refresh_collector(self):
        t = self.coll_tree
        t.clear()
        for i, n in enumerate(self.collected):
            it = QTreeWidgetItem([n.name, human_size(n.size)])
            it.setData(0, Qt.UserRole, i)
            it.setToolTip(0, n.path())
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            it.setSizeHint(0, QSize(10, 30))
            t.addTopLevelItem(it)
        total = sum(n.size for n in self.collected)
        self.coll_sum.setText(f"{len(self.collected)} {'Objekt' if len(self.collected) == 1 else 'Objekte'} · {human_size(total)}" if self.collected
                              else "Sammelfach ist leer")
        has = bool(self.collected)
        self.btn_delete.setEnabled(has)
        self.btn_coll_clear.setEnabled(has)
        self.btn_coll_remove.setEnabled(has)
        self.tabs.setTabText(2, f"SAMMELFACH ({len(self.collected)})" if has else "SAMMELFACH")

    def _coll_remove_sel(self):
        its = self.coll_tree.selectedItems()
        if its:
            self.collected.pop(its[0].data(0, Qt.UserRole))
            self._refresh_collector()

    def _coll_clear(self):
        self.collected = []
        self._refresh_collector()

    def _coll_goto(self, it):
        self.goto_node(self.collected[it.data(0, Qt.UserRole)])

    def delete_collected(self):
        nodes = list(self.collected)
        if not nodes or self.root is None:
            return
        total = sum(n.size for n in nodes)
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Sammelfach leeren")
        if self.demo:
            box.setText(f"Demo-Modus: {len(nodes)} {'Objekt' if len(nodes) == 1 else 'Objekte'} ({human_size(total)}) würden entfernt.")
            box.setInformativeText("Es werden keine echten Dateien angefasst.")
        else:
            box.setText(f"{len(nodes)} {'Objekt' if len(nodes) == 1 else 'Objekte'} ({human_size(total)}) in den Papierkorb verschieben?")
            box.setInformativeText("Die Objekte werden in den Papierkorb verschoben. Sehr große Objekte, "
                                   "die nicht in den Papierkorb passen, kann Windows endgültig löschen.")
        yes = box.addButton("In den Papierkorb", QMessageBox.AcceptRole)
        box.addButton("Abbrechen", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is not yes:
            return
        trash = None
        if not self.demo:
            try:
                from send2trash import send2trash as trash  # type: ignore
            except Exception:
                QMessageBox.critical(self, "Fehler", "Das Modul 'send2trash' fehlt – es wird nichts gelöscht.")
                return
        failed: list[tuple[Node, str]] = []
        freed = 0
        for n in nodes:
            try:
                if trash is not None:
                    trash(n.path())
            except Exception as ex:
                failed.append((n, str(ex)))
                continue
            freed += n.size
            remove_node(n)
        free_node = find_child(self.root, FREE)
        if free_node is not None and freed:
            free_node.size += freed
            self.root.size += freed
            self.root.children.sort(key=lambda x: x.size, reverse=True)
        self.collected = [n for n, _ in failed]
        self._refresh_collector()
        self.refresh_all()
        if failed:
            QMessageBox.warning(self, "Nicht alles gelöscht",
                                f"{len(failed)} Objekt(e) konnten nicht verschoben werden:\n\n" +
                                "\n".join(f"{n.name}: {m}" for n, m in failed[:8]))
        else:
            QMessageBox.information(self, "Fertig", f"{human_size(freed)} freigegeben.")


# =====================================================================
# Hauptfenster
# =====================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{__version__}")
        self.setWindowIcon(make_icon())
        self.resize(1360, 820)
        self.setMinimumSize(1100, 680)
        self.setAcceptDrops(True)
        self._scanner: Scanner | None = None
        self._scan_volume: VolumeInfo | None = None
        self._thread: threading.Thread | None = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)

        central = QWidget()
        self.setCentralWidget(central)
        v = QVBoxLayout(central)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 10, 18, 10)
        logo = QLabel()
        logo.setPixmap(make_pixmap(28))
        hl.addWidget(logo)
        hl.addWidget(_label("DISK ATLAS", "kicker"))
        hl.addWidget(_label(f"v{__version__}", "muted"))
        hl.addStretch(1)
        self.btn_home = _button("Laufwerke")
        self.btn_home.clicked.connect(self.show_start)
        self.btn_rescan = _button("Neu scannen")
        self.btn_rescan.clicked.connect(self.rescan)
        self.btn_open = _button("Ordner scannen …", accent=True)
        self.btn_open.clicked.connect(self.choose_folder)
        for b in (self.btn_home, self.btn_rescan, self.btn_open):
            hl.addWidget(b)
        v.addWidget(header)

        self.stack = QStackedWidget()
        self.start = StartPage()
        self.start.scanRequested.connect(self.start_scan)
        self.scan_page = ScanPage()
        self.scan_page.cancelRequested.connect(self.cancel_scan)
        self.result = ResultPage()
        self.stack.addWidget(self.start)
        self.stack.addWidget(self.scan_page)
        self.stack.addWidget(self.result)
        v.addWidget(self.stack, 1)

        self.status = self.statusBar()
        self.status.setSizeGripEnabled(False)
        self.status_lbl = QLabel("Bereit.")
        self.status_lbl.setContentsMargins(14, 0, 0, 0)
        self.status.addWidget(self.status_lbl, 1)

        QShortcut(QKeySequence("Backspace"), self, activated=self._shortcut_up)
        QShortcut(QKeySequence("Alt+Left"), self, activated=self._shortcut_up)
        QShortcut(QKeySequence("F5"), self, activated=self.rescan)
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.choose_folder)
        self._last_path: str | None = None
        self._update_header()

    # ---------------------------------------------------------- Navigation
    def _update_header(self):
        on_result = self.stack.currentWidget() is self.result
        scanning = self.stack.currentWidget() is self.scan_page
        self.btn_rescan.setVisible(on_result and not self.result.demo)
        self.btn_home.setVisible(not scanning)
        self.btn_open.setVisible(not scanning)

    def show_start(self):
        self.stack.setCurrentWidget(self.start)
        self.status_lbl.setText("Bereit.")
        self._update_header()

    def _shortcut_up(self):
        if self.stack.currentWidget() is self.result:
            self.result.go_up()

    def choose_folder(self):
        if self._scanner is not None and not self._scanner.finished:
            return
        d = QFileDialog.getExistingDirectory(self, "Ordner zum Scannen auswählen")
        if d:
            self.start_scan(d)

    def rescan(self):
        if self._last_path and not self.result.demo:
            self.start_scan(self._last_path)

    # --------------------------------------------------------------- Scan
    def start_scan(self, path: str):
        if self._scanner is not None and not self._scanner.finished:
            return
        path = os.path.abspath(path)
        if not os.path.isdir(path):
            QMessageBox.warning(self, "Kein Ordner", f"„{path}“ ist kein Ordner.")
            return
        self._last_path = path
        self._scan_volume = match_volume(path)
        self._scanner = Scanner(path)
        self._thread = threading.Thread(target=self._scanner.run, daemon=True)
        self._thread.start()
        self.scan_page.begin(path)
        self.stack.setCurrentWidget(self.scan_page)
        self.status_lbl.setText(f"Scanne {path} …")
        self._update_header()
        self._timer.start(150)

    def cancel_scan(self):
        if self._scanner:
            self._scanner.cancel()
            self.scan_page.kicker.setText("WIRD ABGEBROCHEN …")

    def _poll(self):
        sc = self._scanner
        if sc is None:
            self._timer.stop()
            return
        self.scan_page.update_stats(sc)
        if sc.finished:
            self._timer.stop()
            self.scan_page.end()
            self.scan_page.kicker.setText("SCAN LÄUFT")
            self._finish_scan(sc)

    def _finish_scan(self, sc: Scanner):
        if sc.error:
            QMessageBox.critical(self, "Scan fehlgeschlagen", sc.error)
            self.show_start()
            return
        if sc.cancelled:
            self.show_start()
            self.status_lbl.setText("Scan abgebrochen.")
            return
        root = sc.root
        if self._scan_volume is not None:
            now = match_volume(sc.path) or self._scan_volume
            free = max(0, now.free)
            hidden = max(0, now.total - free - root.size)
            if free:
                root.children.append(Node("Freier Speicher", FREE, free, root))
            if hidden:
                root.children.append(Node("Nicht erfasst (System/geschützt)", HIDDEN, hidden, root))
            root.size += free + hidden
            root.children.sort(key=lambda n: n.size, reverse=True)
        self.show_result(root, demo=False,
                         info=f"{human_int(root.count)} Dateien · {human_int(sc.dirs)} Ordner · "
                              f"{human_int(sc.errors)} nicht lesbar · Scan {human_duration(sc.elapsed)}")

    def show_result(self, root: Node, demo: bool = False, info: str = ""):
        self.result.load(root, demo=demo)
        self.stack.setCurrentWidget(self.result)
        self._update_header()
        total = human_size(root.size)
        prefix = "DEMO-DATEN · " if demo else f"{root.name} · "
        self.status_lbl.setText(f"{prefix}{total}" + (f" · {info}" if info else ""))

    # ---------------------------------------------------------- Drag & Drop
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for u in e.mimeData().urls():
            p = u.toLocalFile()
            if p and os.path.isdir(p):
                self.start_scan(p)
                return
            if p and os.path.isfile(p):
                self.start_scan(os.path.dirname(p))
                return

    def closeEvent(self, e):
        if self._scanner and not self._scanner.finished:
            self._scanner.cancel()
        super().closeEvent(e)


# =====================================================================
def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    demo = "--demo" in argv
    paths = [a for a in argv[1:] if not a.startswith("--")]
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setStyleSheet(theme.STYLE)
    app.setFont(QFont(theme.FONT_FAMILY, 10))
    win = MainWindow()
    win.show()
    if demo:
        win.show_result(build_demo(), demo=True)
    elif paths:
        QTimer.singleShot(100, lambda: win.start_scan(paths[0]))
    return app.exec()
