"""GUI-Rauchtest (offscreen). Nutzung: python tests/smoke_gui.py [ausgabeordner]"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PySide6.QtCore import QPoint, QPointF, Qt, QTimer  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from disk_atlas import theme  # noqa: E402
from disk_atlas.app import MainWindow  # noqa: E402
from disk_atlas.demo import build_demo  # noqa: E402
from disk_atlas.model import DIR  # noqa: E402


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
    os.makedirs(out, exist_ok=True)
    app = QApplication([])
    app.setStyleSheet(theme.STYLE)
    w = MainWindow()
    w.show()
    app.processEvents()
    w.grab().save(os.path.join(out, "1_start.png"))

    w.show_result(build_demo(), demo=True)
    app.processEvents()
    w.result.chart._t = 1.0
    w.result.chart._anim.stop()
    w.grab().save(os.path.join(out, "2_ergebnis.png"))

    # Hover in Ring 1 simulieren
    chart = w.result.chart
    cx, cy, r0, rw, _, _ = chart._geom
    pos = QPointF(cx + r0 + rw * 0.5 + 40, cy - 60)
    chart.mouseMoveEvent(QMouseEvent(QMouseEvent.MouseMove, pos, pos, Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    w.grab().save(os.path.join(out, "3_hover.png"))

    # Hineinzoomen
    first_dir = next(c for c in w.result.view.children if c.kind == DIR)
    w.result.set_view(first_dir, animate=False)
    w.result.add_to_collector(first_dir.children[0])
    w.result.tabs.setCurrentIndex(2)
    app.processEvents()
    w.grab().save(os.path.join(out, "4_zoom_sammelfach.png"))
    assert w.result.view is first_dir
    assert w.result.collected

    # Löschen im Demo-Modus (nichts Echtes)
    before = w.result.root.size
    n = w.result.collected[0]
    from disk_atlas import app as appmod
    appmod.QMessageBox.exec = lambda self: 0
    appmod.QMessageBox.clickedButton = lambda self: None
    print("OK", out, before, n.size)


if __name__ == "__main__":
    main()
