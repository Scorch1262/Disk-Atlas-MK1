"""Datenmodell: schlanker Baum aus Knoten (Dateien, Ordner, Sammelposten)."""
from __future__ import annotations

import heapq
import os
from operator import attrgetter

FILE, DIR, SMALL, FREE, HIDDEN = 0, 1, 2, 3, 4

_by_size = attrgetter("size")


class Node:
    __slots__ = ("name", "size", "kind", "children", "parent", "count")

    def __init__(self, name: str, kind: int, size: int = 0, parent: "Node | None" = None):
        self.name = name
        self.kind = kind
        self.size = size
        self.parent = parent
        self.children: list[Node] | None = [] if kind == DIR else None
        self.count = 1 if kind == FILE else 0  # Anzahl Dateien in/unter diesem Knoten

    @property
    def is_real(self) -> bool:
        """Echtes Objekt im Dateisystem (nicht Frei/Verborgen/Sammelposten)."""
        return self.kind in (FILE, DIR)

    def path(self) -> str:
        parts = []
        n = self
        while n.parent is not None:
            parts.append(n.name)
            n = n.parent
        parts.reverse()
        return os.path.join(n.name, *parts) if parts else n.name

    def fs_path(self) -> str:
        """Pfad, der im Dateimanager angezeigt werden kann (Sammelposten -> Ordner)."""
        if self.kind == SMALL and self.parent is not None:
            return self.parent.path()
        return self.path()

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n
            n = n.parent

    def is_inside(self, other: "Node") -> bool:
        """True, wenn self gleich other ist oder darunter liegt."""
        n: Node | None = self
        while n is not None:
            if n is other:
                return True
            n = n.parent
        return False


def finalize(root: Node) -> None:
    """Berechnet Größen/Anzahlen bottom-up und sortiert alle Kinder absteigend."""
    order: list[Node] = []
    stack = [root]
    while stack:
        n = stack.pop()
        order.append(n)
        if n.children:
            stack.extend(c for c in n.children if c.kind == DIR)
    for n in reversed(order):
        if n.kind != DIR:
            continue
        s = 0
        cnt = 0
        for c in n.children:
            s += c.size
            cnt += c.count
        n.size = s
        n.count = cnt
        n.children.sort(key=_by_size, reverse=True)


def remove_node(node: Node) -> None:
    """Entfernt einen Knoten und korrigiert Größen aller Vorfahren."""
    p = node.parent
    if p is None:
        return
    p.children.remove(node)
    s, c = node.size, node.count
    a = p
    while a is not None:
        a.size -= s
        a.count -= c
        a.children.sort(key=_by_size, reverse=True)
        a = a.parent
    node.parent = None


def iter_files(root: Node):
    stack = [root]
    while stack:
        n = stack.pop()
        if n.kind == FILE:
            yield n
        elif n.children:
            stack.extend(n.children)


def top_files(root: Node, n: int = 200) -> list[Node]:
    return heapq.nlargest(n, iter_files(root), key=_by_size)


def find_child(node: Node, kind: int) -> Node | None:
    for c in node.children or ():
        if c.kind == kind:
            return c
    return None
