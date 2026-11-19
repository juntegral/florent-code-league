"""The map bank in maps/bank/ and the .map26 codec (tools/mapgen/). Reads only bank maps, the hand-made dev maps and the
profile of the ten non-sealed pool maps."""
import collections
import glob
import hashlib
import json
import os
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "mapgen"))
import mapcodec as mc  # noqa: E402

INDEX = os.path.join(REPO, "maps", "bank", "index.json")


class TestCodec(unittest.TestCase):
    def test_round_trip_of_editor_maps_is_byte_identical(self):
        files = sorted(glob.glob(os.path.join(REPO, "maps", "dev", "*.map26")))
        self.assertGreaterEqual(len(files), 20)
        for p in files:
            with open(p, "rb") as f:
                raw = f.read()
            self.assertEqual(mc.encode(mc.decode(raw)), raw, p)

    def test_pit_fields(self):
        m = {"width": 8, "height": 8, "rows": [[0] * 8 for _ in range(8)], "cores": [(0, 1, 1), (1, 5, 5)], "symmetry": 0,
             "game_mode": 1, "pit": {"axis": "y", "at": 4, "width": 3}}
        d = mc.decode(mc.encode(m))
        self.assertEqual(d["pit"], {"axis": "y", "at": 4, "width": 3})
        self.assertEqual(d["game_mode"], 1)
        self.assertEqual(d["cores"], [(0, 1, 1), (1, 5, 5)])


@unittest.skipUnless(os.path.exists(INDEX), "no map bank")
class TestBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx = json.load(open(INDEX, encoding="utf-8"))["maps"]

    def test_sixty_maps_with_matching_hashes(self):
        self.assertEqual(len(self.idx), 60)
        for e in self.idx:
            with open(os.path.join(REPO, e["file"]), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), e["sha256"], e["name"])
        self.assertEqual(len({e["name"] for e in self.idx}), 60)

    def test_coverage(self):
        sizes = [(e["w"], e["h"]) for e in self.idx]
        self.assertEqual((min(w for w, _ in sizes), max(w for w, _ in sizes)), (8, 30))
        self.assertEqual((min(h for _, h in sizes), max(h for _, h in sizes)), (8, 30))
        self.assertGreaterEqual(sum(1 for w, h in sizes if w != h), 15)
        self.assertEqual(set(e["sym"] for e in self.idx), {"rot", "mx", "my"})
        self.assertTrue(all(c >= 15 for c in collections.Counter(e["sym"] for e in self.idx).values()))
        self.assertEqual(set(e["wall_style"] for e in self.idx), {"none", "sparse", "medium", "heavy"})
        self.assertEqual(set(e["size_class"] for e in self.idx), {"small", "mid", "large"})
        islands = [e for e in self.idx if e["pit"]]
        self.assertGreaterEqual(len(islands), 10)
        self.assertGreaterEqual(sum(1 for e in islands if e["economy"]), 6)
        self.assertGreaterEqual(sum(1 for e in islands if not e["economy"]), 3)
        self.assertTrue(any(e["pit"]["width"] <= 2 for e in islands) and any(e["pit"]["width"] > 2 for e in islands))
        self.assertEqual(collections.Counter(e["group"] for e in self.idx), {"fresh": 55, "select": 5})

    def test_each_map_is_well_formed(self):
        for e in self.idx:
            m = mc.read(os.path.join(REPO, e["file"]))
            self.assertEqual((m["width"], m["height"]), (e["w"], e["h"]))
            self.assertEqual(len(m["rows"]), m["height"])
            self.assertTrue(all(len(r) == m["width"] for r in m["rows"]))
            (ta, xa, ya), (tb, xb, yb) = m["cores"]
            self.assertEqual((ta, tb), (0, 1))
            self.assertGreaterEqual(max(abs(xa - xb), abs(ya - yb)), 4, e["name"])
            for x, y in ((xa, ya), (xb, yb)):
                self.assertTrue(x + 1 < m["width"] and y + 1 < m["height"])
                self.assertTrue(all(m["rows"][y + j][x + i] == 0 for i in (0, 1) for j in (0, 1)))
            flat = [t for r in m["rows"] for t in r]
            self.assertGreaterEqual(flat.count(mc.TI), 4)
            self.assertEqual(flat.count(mc.TI) % 2, 0)          # mirrored: ore comes in pairs
            self.assertEqual(flat.count(mc.VOLT) % 2, 0)
            if m["pit"]:
                self.assertEqual(m["pit"]["at"], (m["height"] if m["pit"]["axis"] == "y" else m["width"]) // 2)
                self.assertTrue(1 <= m["pit"]["width"] <= 12)

    def test_symmetry_of_tiles(self):
        for e in self.idx:
            m = mc.read(os.path.join(REPO, e["file"]))
            w, h, sym = m["width"], m["height"], mc.SYMS[m["symmetry"]]
            for y in range(h):
                for x in range(w):
                    mx, my = (w - 1 - x, h - 1 - y) if sym == "rot" else ((w - 1 - x, y) if sym == "mx" else (x, h - 1 - y))
                    self.assertEqual(m["rows"][y][x], m["rows"][my][mx], "%s %d,%d" % (e["name"], x, y))

    def test_pool_profile_script_never_names_the_sealed_list(self):
        src = open(os.path.join(REPO, "tools", "mapgen", "pool_profile.py"), encoding="utf-8").read()
        self.assertEqual(src.count('"select"'), 1)
        self.assertEqual(src.count('"confirm"'), 1)
        self.assertNotIn('"score"', src)
        prof = json.load(open(os.path.join(REPO, "maps", "bank", "pool_profile.json"), encoding="utf-8"))["maps"]
        self.assertEqual(len(prof), 10)
        self.assertEqual(sorted(e["phase"] for e in prof.values()), ["confirm"] * 5 + ["select"] * 5)


if __name__ == "__main__":
    unittest.main()
