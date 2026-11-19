"""Test backend: a candidate 'fake:<s>' has true strength s; one pair has E[d] = s_cand - s_base (clamped)."""
import hashlib

from ..backend import Backend, PairResult

OFFSET = {"select": 0, "confirm": 1000000, "score": 2000000}


class FakeBackend(Backend):
    name = "fake"
    parallel_safe = True

    def __init__(self, seed=0, pool=None):
        self.seed = seed
        self.pool = dict(pool or {})     # phase -> maximum number of units (to test shortages)

    def canonical(self, cand):
        if not isinstance(cand, str) or not cand.startswith("fake:"):
            raise ValueError("not a fake spec: %r" % (cand,))
        try:
            return "fake:%g" % float(cand[5:])
        except ValueError:
            raise ValueError("not a fake spec: %r" % (cand,))

    def units(self, phase, n, exclude):
        if phase not in OFFSET:
            raise ValueError("unknown phase %r" % phase)
        n = min(n, self.pool.get(phase, n))
        out, i = [], OFFSET[phase]
        while len(out) < n:
            u = "u%07d" % i
            i += 1
            if u not in exclude:
                out.append(u)
        return out

    def _u(self, *parts):
        h = hashlib.sha256(repr((self.seed,) + parts).encode()).digest()
        return int.from_bytes(h[:8], "big") / 2.0 ** 64

    def play_pair(self, cand, base, unit, budget):
        delta = float(cand[5:]) - float(base[5:])
        p = min(1.0, max(0.0, 0.5 + delta / 2))
        sc = [1 if self._u(cand, base, unit, budget, colour) < p else 0 for colour in (0, 1)]
        return PairResult(d=float(sc[0] + sc[1] - 1), cost={"runs": 2})

    def currencies(self):
        return ["runs"]

    def game_name(self):
        return "fake"
