"""Erzeugt die README-Bilder (docs/images) offscreen aus Beispieldaten."""
import math
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from disk_atlas import app as appmod, theme  # noqa: E402
from disk_atlas.demo import build_demo  # noqa: E402
from disk_atlas.volumes import VolumeInfo  # noqa: E402

GB = 1024 ** 3


def main():
    out = os.path.join(ROOT, "docs", "images")
    os.makedirs(out, exist_ok=True)
    appmod.list_volumes = lambda: [
        VolumeInfo("C:\\", "System", "NTFS", 931 * GB, 214 * GB),
        VolumeInfo("D:\\", "Daten", "NTFS", 1863 * GB, 1210 * GB),
        VolumeInfo("E:\\", "Sicherung", "exFAT", 3726 * GB, 480 * GB),
    ]
    qa = QApplication([])
    qa.setStyleSheet(theme.STYLE)
    w = appmod.MainWindow()
    w.resize(1360, 820)
    w.show()
    qa.processEvents()
    w.grab().save(os.path.join(out, "1-start.png"))

    w.show_result(build_demo(), demo=True)
    ch = w.result.chart
    ch._anim.stop(); ch._t = 1.0
    qa.processEvents()
    w.grab().save(os.path.join(out, "2-diagramm.png"))

    # Hover auf ein Segment im zweiten Ring
    cx, cy, r0, rw, _, _ = ch._geom
    for ang in range(200, 330, 5):
        r = r0 + rw * 1.5
        pos = QPointF(cx + r * math.sin(math.radians(ang)), cy - r * math.cos(math.radians(ang)))
        hit = ch._hit(pos)
        if hasattr(hit, "seg") and hit.seg.node is not None and hit.seg.level == 1:
            ch.mouseMoveEvent(QMouseEvent(QMouseEvent.MouseMove, pos, pos, Qt.NoButton, Qt.NoButton, Qt.NoModifier))
            break
    w.grab().save(os.path.join(out, "3-hover.png"))

    root = w.result.root
    target = next(c for c in root.children if c.name == "Videos")
    w.result.set_view(target, animate=False)
    ch._anim.stop(); ch._t = 1.0
    schnitt = next(c for c in target.children if c.name == "Schnitt")
    w.result.add_to_collector(next(c for c in schnitt.children if c.name == "Cache"))
    w.result.tabs.setCurrentIndex(2)
    qa.processEvents()
    w.grab().save(os.path.join(out, "4-sammelfach.png"))
    print("Bilder in", out)


if __name__ == "__main__":
    main()
