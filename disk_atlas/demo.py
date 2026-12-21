"""Synthetische Beispieldaten (Start mit --demo). Es werden keine echten Daten gelesen."""
from __future__ import annotations

import random

from .model import DIR, FILE, FREE, HIDDEN, SMALL, Node, finalize

GB = 1024 ** 3
MB = 1024 ** 2

_TREE = {
    "Programme": {"Office": 6.5, "Entwicklung": {"IDE": 4.2, "SDKs": 11.8, "Container": 18.5}, "Grafik": 9.1, "Treiber": 3.4},
    "Spiele": {"Bibliothek A": 64.0, "Bibliothek B": 38.5, "Bibliothek C": 27.2, "Mods": 6.1},
    "Videos": {"Urlaub": 42.0, "Aufnahmen": 55.5, "Schnitt": {"Projekt 1": 14.0, "Projekt 2": 9.5, "Cache": 21.0}},
    "Bilder": {"RAW": 36.0, "Export": 8.4, "Scans": 5.2},
    "Projekte": {"Firmware": 2.1, "CAD": {"Baugruppen": 7.7, "Zeichnungen": 1.9, "Export": 4.8}, "Website": 0.9},
    "Windows": {"System32": 9.8, "WinSxS": 7.4, "Installer": 5.9, "Temp": 3.1},
    "Datensicherung": {"Voll": 120.0, "Inkrementell": 45.0},
    "Downloads": 14.0,
    "Musik": 18.0,
}


def _make(parent: Node, name: str, spec, rnd: random.Random) -> Node:
    if isinstance(spec, dict):
        d = Node(name, DIR, parent=parent)
        parent.children.append(d)
        for k, v in spec.items():
            _make(d, k, v, rnd)
        small = Node(f"{rnd.randint(300, 9000)} kleine Dateien", SMALL, int(rnd.uniform(5, 300) * MB), d)
        small.count = int(small.name.split()[0])
        d.children.append(small)
        return d
    total = int(spec * GB)
    d = Node(name, DIR, parent=parent)
    parent.children.append(d)
    n = rnd.randint(6, 28)
    weights = [rnd.random() ** 3 + 0.02 for _ in range(n)]
    s = sum(weights)
    ext = ["mkv", "iso", "zip", "bin", "dat", "psd", "raw", "pak", "vhd", "mp4"]
    for i, w in enumerate(weights):
        d.children.append(Node(f"datei_{i + 1:02d}.{rnd.choice(ext)}", FILE, max(1, int(total * w / s)), d))
    return d


def build_demo(seed: int = 7) -> Node:
    rnd = random.Random(seed)
    root = Node("Demo-Laufwerk (D:\\)", DIR)
    for k, v in _TREE.items():
        _make(root, k, v, rnd)
    finalize(root)
    free = Node("Freier Speicher", FREE, int(310 * GB), root)
    hidden = Node("Nicht erfasst (System/geschützt)", HIDDEN, int(23 * GB), root)
    root.children.extend([free, hidden])
    root.size += free.size + hidden.size
    root.children.sort(key=lambda n: n.size, reverse=True)
    return root
