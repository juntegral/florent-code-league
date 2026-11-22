"""Diagnosis only (never submit): c_diag_seed (cpu fixed, rng seeded from map size + spawn tile + spawn round) plus the one other place
where a v14 builder reads its own unit id: the walk yield `bot < ct.get_id()` (builder.py, "two of mine face each other: the higher
id waits"). A thin wrapper around ct answers get_id() with 0 at that line only (so the comparison is false for every id and the
decision no longer depends on the id), and with the real id everywhere else (the S_NEWID match needs it). Counts the calls.
experiments/2026-11-22-rng-test."""
import linecache
import sys

import c_diag_seed
from c_diag_seed import Player as _Seed  # noqa: F401  (also applies the rng patch)

_STATS = {"yield_cmp": 0}


class _Ct:
    def __init__(self, ct):
        object.__setattr__(self, "_ct", ct)

    def __getattr__(self, name):
        return getattr(self._ct, name)

    def get_id(self):
        f = sys._getframe(1)
        if f.f_code.co_filename.endswith("builder.py") and "bot < ct.get_id()" in linecache.getline(f.f_code.co_filename, f.f_lineno):
            _STATS["yield_cmp"] += 1
            print("YIELDCMP r=%d" % self._ct.get_current_round(), file=sys.stderr)
            return 0
        return self._ct.get_id()


class Player(_Seed):
    def run(self, ct):
        super().run(_Ct(ct))
