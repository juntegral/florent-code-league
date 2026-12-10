"""Tests of the Florent adapter's may_vary pattern.  python3 -I tools/eval/test_florent.py -v (repo root)"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from florent import MAY_VARY, FlorentAdapter  # noqa: E402

VARY = [b"x = ct.get_cpu_time_elapsed()", b"import time", b"import os, time", b"  import sys, time as t",
        b"from time import perf_counter", b"import datetime", b"from datetime import datetime",
        b"from random import shuffle", b"import random as r", b"random.shuffle(xs)", b"random.seed()",
        b"rng = random.Random()", b"rng = Random( )", b"r = random.SystemRandom()", b"b = os.urandom(4)",
        b"import secrets", b"u = uuid.uuid4()", b"np.random.rand(3)"]
STEADY = [b"import random", b"_RNG = random.Random(0)", b"rng = random.Random(seed)", b"_RNG.shuffle(xs)",
          b"import datetimes_helper", b"import timeit_free", b"from fcode import Controller",
          b"# pick a random target", b"import math, heapq"]


class T(unittest.TestCase):
    def test_pattern(self):
        for src in VARY:
            self.assertTrue(MAY_VARY.search(src), src)
        for src in STEADY:
            self.assertFalse(MAY_VARY.search(src), src)

    def test_repo_bots(self):
        ad = FlorentAdapter.__new__(FlorentAdapter)     # may_vary needs no engine
        root = os.path.dirname(os.path.dirname(HERE))
        self.assertFalse(ad.may_vary(os.path.join(HERE, "fixtures", "idle")))
        self.assertFalse(ad.may_vary(os.path.join(HERE, "fixtures", "walker")))
        for b in ("v15", "v16", "starter"):
            if os.path.isdir(os.path.join(root, "bots", b)):
                self.assertTrue(ad.may_vary(os.path.join(root, "bots", b)), b)


if __name__ == "__main__":
    unittest.main()
