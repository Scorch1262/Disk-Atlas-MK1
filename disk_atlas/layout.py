"""Berechnung der Sunburst-Segmente (reines Python, ohne Qt)."""
from __future__ import annotations

from .model import DIR, FREE, HIDDEN, Node

# Grundfarbtöne (Grad) - Amber/Teal zuerst, passend zu den Dashboards
PALETTE = [38, 174, 214, 268, 340, 140, 18, 196, 300, 78]


class Seg:
    __slots__ = ("node", "parent", "level", "a0", "a1", "hue", "idx", "other", "size")

    def __init__(self, node, parent, level, a0, a1, hue, idx, other=False, size=0):
        self.node: Node | None = node
        self.parent: Node = parent
        self.level = level
        self.a0 = a0
        self.a1 = a1
        self.hue: float | None = hue
        self.idx = idx
        self.other = other
        self.size = size


def compute_layout(root: Node, rings: int = 5, min_deg: float = 0.9) -> list[list[Seg]]:
    """Liefert pro Ring eine nach Winkel sortierte Segmentliste.

    Kinder, deren Winkel kleiner als min_deg wäre, werden pro Elternknoten
    zu einem grauen 'Kleinere Objekte'-Segment (other=True) zusammengefasst.
    """
    levels: list[list[Seg]] = [[] for _ in range(rings)]
    if root.size <= 0 or not root.children:
        return levels
    frontier = [(root, 0.0, 360.0, None)]
    for lvl in range(rings):
        nxt = []
        for parent, a0, a1, hue in frontier:
            kids = parent.children
            if not kids or parent.size <= 0:
                continue
            scale = (a1 - a0) / parent.size
            ang = a0
            consumed = 0
            for i, c in enumerate(kids):
                if c.size <= 0:
                    break
                d = c.size * scale
                if d < min_deg:
                    break
                if lvl == 0:
                    h = None if c.kind in (FREE, HIDDEN) else PALETTE[i % len(PALETTE)]
                else:
                    h = hue
                levels[lvl].append(Seg(c, parent, lvl, ang, ang + d, h, i, size=c.size))
                if c.kind == DIR and c.children:
                    nxt.append((c, ang, ang + d, h))
                ang += d
                consumed += c.size
            rest = parent.size - consumed
            if rest > 0 and a1 - ang > 0.05:
                levels[lvl].append(Seg(None, parent, lvl, ang, a1, hue, 0, other=True, size=rest))
        frontier = nxt
        if not frontier:
            break
    return levels
