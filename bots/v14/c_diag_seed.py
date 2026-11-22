"""Diagnosis only (never submit): c_diag_cpu plus the tie-break rng of every builder and the core seeded from
(map width, height, spawn tile, spawn round) instead of the unit id (docs/architecture-v15.md, seeding).
experiments/2026-11-22-rng-test."""
import random

import builder
import core_unit
from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

_B0 = builder.Builder.__init__
_C0 = core_unit.CoreUnit.__init__


def _seed(ct, tag):
    p = ct.get_position()
    return \
        (((ct.get_current_round() * 1009 + p.x) * 1009 + p.y) * 1009 + 7) & 0xFFFFFFFF


def _b_init(self, ct, cfg):
    _B0(self, ct, cfg)
    self.rng = random.Random(_seed(ct, "b") * 65537 + self.W * 101 + self.H)


def _c_init(self, ct, cfg):
    _C0(self, ct, cfg)
    self.rng = random.Random(_seed(ct, "c") * 65537 + self.W * 101 + self.H)


builder.Builder.__init__ = _b_init
core_unit.CoreUnit.__init__ = _c_init

_Base = make_player(merged(plus(SHIP, REPORT, {"cpu": {"soft_us": 10 ** 9}})))


class Player(_Base):
    pass
