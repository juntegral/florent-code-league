#!/usr/bin/env python3
"""Unit check of bots/v13/diag_hooks.py: the wrapped turret.hold_ok returns what the original returns and prints a V3HOLD line
only when it withholds a shot. Fake unit API; run: python3 -I experiments/2026-11-22-switch-diag/hook_test.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bots", "v13"))
import turret  # noqa: E402
orig = turret.hold_ok
import diag_hooks  # noqa: E402,F401


class P:
    x, y = 3, 4


class CT:
    r = 0
    hp = 100

    def get_tile_building_id(self, t): return 77
    def get_hp(self, b): return self.hp
    def get_current_round(self): return self.r
    def get_id(self): return 5
    def get_position(self): return P()


ct = CT()
st = turret.TurretState()
got = []
for r in range(1, 6):
    ct.r = r
    ok = turret.hold_ok(ct, st, 42, "conveyor")   # HP never drops: two shots made, then the third round is withheld
    got.append(ok)
    if ok:
        st.hold["hps"].append(st.hold["pending"])   # what gunner_turn does after a shot
        st.hold["pending"] = None
print("results", got, "wrapped is original:", turret.hold_ok is orig)
