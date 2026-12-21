"""Erzeugt assets/icon.png und assets/icon.ico aus disk_atlas/icon.py (nur Qt, kein Pillow)."""
import os
import struct
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from PySide6.QtCore import QBuffer, QByteArray, QIODevice  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from disk_atlas.icon import make_pixmap  # noqa: E402


def png_bytes(size):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    make_pixmap(size).save(buf, "PNG")
    return bytes(ba)


def main():
    app = QGuiApplication([])
    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)
    make_pixmap(512).save(os.path.join(assets, "icon.png"), "PNG")
    sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = [png_bytes(s) for s in sizes]
    head = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for s, data in zip(sizes, imgs):
        wh = 0 if s >= 256 else s
        entries += struct.pack("<BBBBHHII", wh, wh, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(os.path.join(assets, "icon.ico"), "wb") as f:
        f.write(head + entries + b"".join(imgs))
    print("icon.ico / icon.png geschrieben")


if __name__ == "__main__":
    main()
