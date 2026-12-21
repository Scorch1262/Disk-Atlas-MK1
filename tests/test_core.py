import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from disk_atlas.layout import compute_layout  # noqa: E402
from disk_atlas.model import DIR, FILE, SMALL, finalize, remove_node, top_files  # noqa: E402
from disk_atlas.scanner import Scanner  # noqa: E402
from disk_atlas.util import human_int, human_size  # noqa: E402


def _write(path, size):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"x" * size)


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        _write(os.path.join(t, "a", "big1.bin"), 5000)
        _write(os.path.join(t, "a", "big2.bin"), 3000)
        _write(os.path.join(t, "a", "tiny.txt"), 10)
        _write(os.path.join(t, "b", "sub", "big3.bin"), 8000)
        _write(os.path.join(t, "top.bin"), 1000)
        os.makedirs(os.path.join(t, "leer"))

    def tearDown(self):
        self.tmp.cleanup()

    def scan(self):
        sc = Scanner(self.tmp.name, threads=4, small_limit=1000, allocated=False)
        root = sc.run()
        self.assertIsNone(sc.error)
        return sc, root

    def test_totals(self):
        sc, root = self.scan()
        self.assertEqual(root.size, 5000 + 3000 + 10 + 8000 + 1000)
        self.assertEqual(root.count, 5)
        self.assertEqual(sc.dirs, 4)
        self.assertEqual(sc.files, 5)

    def test_sorted_desc_and_small_group(self):
        _, root = self.scan()
        sizes = [c.size for c in root.children]
        self.assertEqual(sizes, sorted(sizes, reverse=True))
        a = next(c for c in root.children if c.name == "a")
        self.assertEqual(a.size, 8010)
        small = [c for c in a.children if c.kind == SMALL]
        self.assertEqual(len(small), 1)
        self.assertEqual(small[0].size, 10)

    def test_paths(self):
        _, root = self.scan()
        big3 = top_files(root, 1)[0]
        self.assertEqual(big3.name, "big3.bin")
        self.assertEqual(big3.path(), os.path.join(self.tmp.name, "b", "sub", "big3.bin"))
        self.assertTrue(os.path.exists(big3.path()))

    def test_remove_node_updates_ancestors(self):
        _, root = self.scan()
        big3 = top_files(root, 1)[0]
        before = root.size
        remove_node(big3)
        self.assertEqual(root.size, before - 8000)
        self.assertEqual(root.count, 4)
        self.assertIsNone(big3.parent)

    def test_cancel(self):
        sc = Scanner(self.tmp.name, threads=2)
        sc.cancel()
        sc.run()
        self.assertTrue(sc.cancelled)

    def test_missing_path(self):
        sc = Scanner(os.path.join(self.tmp.name, "gibt-es-nicht"))
        sc.run()
        self.assertIsNotNone(sc.error)

    def test_layout_covers_circle(self):
        _, root = self.scan()
        levels = compute_layout(root, rings=5, min_deg=0.9)
        lvl0 = levels[0]
        self.assertAlmostEqual(sum(s.a1 - s.a0 for s in lvl0), 360.0, places=3)
        for s in lvl0[1:]:
            pass
        angs = [s.a0 for s in lvl0]
        self.assertEqual(angs, sorted(angs))

    def test_layout_groups_tiny_items(self):
        from disk_atlas.model import Node
        root = Node("r", DIR)
        big = Node("big", FILE, 1_000_000, root)
        root.children.append(big)
        for i in range(50):
            root.children.append(Node(f"t{i}", FILE, 10, root))
        finalize(root)
        lvl0 = compute_layout(root, rings=2, min_deg=0.9)[0]
        self.assertTrue(any(s.other for s in lvl0))
        self.assertAlmostEqual(sum(s.a1 - s.a0 for s in lvl0), 360.0, places=3)

    def test_format(self):
        self.assertEqual(human_size(0), "0 B")
        self.assertEqual(human_size(1536), "1,5 KB")
        self.assertEqual(human_int(1234567), "1.234.567")


if __name__ == "__main__":
    unittest.main()
