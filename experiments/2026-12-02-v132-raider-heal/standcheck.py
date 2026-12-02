#!/usr/bin/env python3
"""v132 stand rule check without a game: Raider.heal_turn on a fake board (the real map's walls + a few entities).
  python3 -I standcheck.py UPDIR   (UPDIR: an upload-shaped bots folder, e.g. SCRATCH/up/H2)
Each case: map, our spike S, enemy spikes, enemy builders, our raider tile, side; prints the stand tiles heal_turn
accepts (the tiles it walks to / heals from) or the drop reason, read from the DL line it prints."""
import io
import os
import sys
from contextlib import redirect_stdout

UP = os.path.abspath(sys.argv[1])
sys.path.insert(0, UP)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
import run103  # noqa: E402
from fcode import EntityType, Position  # noqa: E402
import throwraid  # noqa: E402


class Env:
    def __init__(self, name):
        self.name = name


class Fake:
    """Enough of the controller for heal_turn: vision r2 20, our team 'A'."""

    def __init__(self, rows, w, h, me, ents, r=100):
        self.rows, self.w, self.h, self.me, self.r = rows, w, h, me, r
        self.ents = ents        # id -> (team, kind, (x, y), hp, max)
        self.healed = None
        self.moved = None

    def get_team(self, i=None):
        return "A" if i is None else self.ents[i][0]

    def get_entity_type(self, i=None):
        return EntityType.BUILDER_BOT if i is None else self.ents[i][1]

    def get_position(self, i=None):
        return Position(*self.me) if i is None else Position(*self.ents[i][2])

    def get_hp(self, i=None):
        return 40 if i is None else self.ents[i][3]

    def get_max_hp(self, i=None):
        return 40 if i is None else self.ents[i][4]

    def get_current_round(self):
        return self.r

    def get_map_width(self):
        return self.w

    def get_map_height(self):
        return self.h

    def is_in_vision(self, p):
        return (p.x - self.me[0]) ** 2 + (p.y - self.me[1]) ** 2 <= 20

    def get_tile_env(self, p):
        return Env("WALL" if self.rows[p.y][p.x] in (1, 5) else "EMPTY")

    def _at(self, p, units):
        for i, e in self.ents.items():
            if e[2] == (p.x, p.y) and (e[1] == EntityType.BUILDER_BOT) == units:
                return i
        return None

    def get_tile_building_id(self, p):
        return self._at(p, False)

    def get_tile_builder_bot_id(self, p):
        if (p.x, p.y) == self.me:
            return 0
        return self._at(p, True)

    def get_nearby_buildings(self, d=None):
        return [i for i, e in self.ents.items() if e[1] != EntityType.BUILDER_BOT and self.is_in_vision(Position(*e[2]))]

    def get_nearby_units(self, d=None):
        return [i for i, e in self.ents.items() if e[1] == EntityType.BUILDER_BOT and self.is_in_vision(Position(*e[2]))]

    def get_attackable_tiles_from(self, *a):
        return []

    def get_direction(self, i):
        return None

    def get_move_cooldown(self):
        return 0

    def can_act(self):
        return True

    def get_global_resources(self):
        return 500

    def can_heal(self, p):
        return True

    def heal(self, p):
        self.healed = (p.x, p.y)

    def can_move(self, d):
        return True

    def move(self, d):
        self.moved = d

    def get_id(self):
        return 1


CASES = [
    # name, map, S, enemy spikes, enemy builders, raider tile, our other spikes
    ("sognefjord A smoke r40 (clk87a): S (30,11), enemy spike (29,11), its builder (28,11)", "sognefjord",
     (30, 11), [(29, 11)], [(28, 11)], (31, 11), [(30, 10)]),
    ("same, builder at (28,12) (r47)", "sognefjord", (30, 11), [(29, 11)], [(28, 12)], (31, 11), [(30, 10)]),
    ("same, builder steps to (31,12) beside a side tile", "sognefjord", (30, 11), [(29, 11)], [(31, 12)], (31, 11),
     [(30, 10)]),
    ("two enemy spikes reach S: (29,11), (29,12)", "sognefjord", (30, 11), [(29, 11), (29, 12)], [(28, 12)], (31, 11),
     [(30, 10)]),
    ("S (30,10), enemy spike (29,11) reaches (31,11)? stands of S", "sognefjord", (30, 10), [(29, 11)], [], (31, 10),
     []),
]


def main():
    import params
    import mapcfg  # noqa: F401
    for name, m, S, esp, ebs, me, oth in CASES:
        w, h, rows, _ = run103.board(run103.mapcodec.read(os.path.join("/home/user/florent-code-league/maps", m + ".map26")))
        for side in (1, 2):
            ents = {10: ("A", EntityType.SPIKE, S, 28, 40)}
            k = 11
            for t in oth:
                ents[k] = ("A", EntityType.SPIKE, t, 40, 40)
                k += 1
            for t in esp:
                ents[k] = ("B", EntityType.SPIKE, t, 40, 40)
                k += 1
            for t in ebs:
                ents[k] = ("B", EntityType.BUILDER_BOT, t, 40, 40)
                k += 1
            ct = Fake(rows, w, h, me, ents)
            R = throwraid.Raider.__new__(throwraid.Raider)
            R.cfg = {"debug": {"mark": True}, "lam": {"hold_all": False, "tier": False}}
            R.heal = (4, 16, 10, side, 30)
            R.own = {S}
            R.htgt = None
            R.hban = {}
            R.hoff = False
            R.avoid = False
            R.esp, R.etur, R.dsp, R.dln, R.dmode = set(), {}, set(), set(), 0
            R.stats = {}
            R.commit = False
            R.blk = set()
            R.siege = None
            R.E = (32, 11) if m == "sognefjord" else (1, 1)
            seen = {}
            R.step_to = lambda c, goals: seen.setdefault("goals", sorted(goals)) and "moved"
            buf = io.StringIO()
            with redirect_stdout(buf):
                used = R.heal_turn(ct, Position(*me), 100)
            out = [ln.split(" ", 7)[-1] for ln in buf.getvalue().splitlines() if ln.startswith("DL ")]
            print("%-90s side=%d used=%s healed=%s walk_to=%s %s" % (name, side, used, ct.healed, seen.get("goals"), out))
    del params


if __name__ == "__main__":
    main()
