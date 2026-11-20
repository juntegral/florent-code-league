"""Unit tests for the reactive puppet (branch.PUPPET, mode "react") on a tiny fixture: a stand-in `fcode` module and a
grid controller, so the tests run without the engine. Run: python3 -I tools/replay/test_puppet.py
The whole-game check (the baseline still reproduces the server game) is experiments/2026-11-20-judge3."""
import enum
import importlib.util
import io
import json
import os
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branch  # noqa: E402


# ---------------------------------------------------------------- stand-in fcode

class Direction(enum.Enum):
    NORTH = (0, -1)
    NORTHEAST = (1, -1)
    EAST = (1, 0)
    SOUTHEAST = (1, 1)
    SOUTH = (0, 1)
    SOUTHWEST = (-1, 1)
    WEST = (-1, 0)
    NORTHWEST = (-1, -1)
    CENTRE = (0, 0)

    def delta(self):
        return self.value


class EntityType(enum.Enum):
    BUILDER_BOT = "builder_bot"
    CORE = "core"
    GUNNER = "gunner"
    SENTINEL = "sentinel"
    LAUNCHER = "launcher"
    SPIKE = "spike"
    CONVEYOR = "conveyor"
    SPLITTER = "splitter"
    HARVESTER = "harvester"
    BARRIER = "barrier"
    MINE = "mine"


class Position:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def add(self, d):
        dx, dy = d.delta()
        return Position(self.x + dx, self.y + dy)

    def __eq__(self, o):
        return (self.x, self.y) == (o.x, o.y)

    def __hash__(self):
        return hash((self.x, self.y))


FAKE = types.ModuleType("fcode")
FAKE.Direction, FAKE.EntityType, FAKE.Position = Direction, EntityType, Position

BUILDING_PASSABLE = ("conveyor", "splitter", "mine")


class World:
    """Entities {id: [team, kind, x, y]}; walls; a log of what the puppet did."""

    def __init__(self, w=9, h=9, walls=()):
        self.w, self.h, self.walls = w, h, set(walls)
        self.ents = {}
        self.log = []
        self.next_id = 900

    def at(self, x, y, bots):
        for i, e in self.ents.items():
            if (e[2], e[3]) == (x, y) and ((e[1] == "builder_bot") == bots):
                return i
        return None


class Ct:
    def __init__(self, world, me, r):
        self.w, self.me, self.r = world, me, r
        self.acted = False

    def _e(self, i=None):
        return self.w.ents[self.me if i is None else i]

    def get_current_round(self):
        return self.r

    def get_id(self):
        return self.me

    def get_entity_type(self, i=None):
        return EntityType(self._e(i)[1])

    def get_position(self, i=None):
        e = self._e(i)
        return Position(e[2], e[3])

    def get_team(self, i=None):
        return self._e(i)[0]

    def get_map_width(self):
        return self.w.w

    def get_map_height(self):
        return self.w.h

    def is_in_vision(self, q):
        return True

    def _inside(self, q):
        return 0 <= q.x < self.w.w and 0 <= q.y < self.w.h and (q.x, q.y) not in self.w.walls

    def get_tile_builder_bot_id(self, q):
        return self.w.at(q.x, q.y, True)

    def get_tile_building_id(self, q):
        return self.w.at(q.x, q.y, False)

    def is_tile_passable(self, q):
        b = self.w.at(q.x, q.y, False)
        return self._inside(q) and (b is None or self.w.ents[b][1] in BUILDING_PASSABLE)

    def can_move(self, d):
        if self.acted or d not in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
            return False
        q = self.get_position().add(d)
        return self.is_tile_passable(q) and self.w.at(q.x, q.y, True) is None

    def move(self, d):
        if not self.can_move(d):
            raise ValueError("Cannot move")
        q = self.get_position().add(d)
        self._e()[2:4] = [q.x, q.y]
        self.acted = True
        self.w.log.append(("move", self.me, (q.x, q.y)))

    def can_build(self, k, q, extra=None):
        p = self.get_position()
        return (not self.acted and abs(p.x - q.x) + abs(p.y - q.y) == 1 and self._inside(q)
                and self.w.at(q.x, q.y, False) is None and self.w.at(q.x, q.y, True) is None)

    def build(self, k, q, extra=None):
        if not self.can_build(k, q, extra):
            raise ValueError("Cannot build")
        self.w.next_id += 1
        self.w.ents[self.w.next_id] = [self.get_team(), k.value, q.x, q.y]
        self.acted = True
        self.w.log.append(("build", self.me, k.value, (q.x, q.y)))

    def can_fire(self, q):
        p = self.get_position()
        return not self.acted and max(abs(p.x - q.x), abs(p.y - q.y)) == 1

    def fire(self, q):
        if not self.can_fire(q):
            raise ValueError("Cannot fire")
        self.acted = True
        self.w.log.append(("fire", self.me, (q.x, q.y)))

    def heal(self, q):
        self.w.log.append(("heal", self.me, (q.x, q.y)))

    def write_store(self, i, v):
        pass


def load_puppet(script, team, react_from):
    """branch.write_puppet's folder, imported with the stand-in fcode and PUPPET_REACT_FROM."""
    d = tempfile.mkdtemp()
    branch.write_puppet(script, team, d, mode="react")
    old_env = os.environ.get("PUPPET_REACT_FROM")
    os.environ["PUPPET_REACT_FROM"] = str(react_from)
    saved = sys.modules.get("fcode")
    sys.modules["fcode"] = FAKE
    try:
        spec = importlib.util.spec_from_file_location("puppet_%d" % id(d), os.path.join(d, "puppet.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        if saved is None:
            sys.modules.pop("fcode", None)
        else:
            sys.modules["fcode"] = saved
        if old_env is None:
            os.environ.pop("PUPPET_REACT_FROM", None)
        else:
            os.environ["PUPPET_REACT_FROM"] = old_env
    return mod


def script(acts, born, pos=None, team="B"):
    other = "A" if team == "B" else "B"
    return {"teams": {team: acts, other: {}}, "comm": {team: [], other: []},
            "born": {team: born, other: []}, "pos": {team: pos or {}, other: {}}}


def turn(mod, unit, world, me, r):
    buf = io.StringIO()
    with redirect_stdout(buf):
        unit.run(Ct(world, me, r))
    return buf.getvalue()


class Spike(unittest.TestCase):
    def setUp(self):
        self.w = World()
        self.w.ents[20] = ["B", "spike", 4, 4]
        sc = script({"5": {"20": [["spike"]]}}, [[0, "spike", 4, 4, 20]])
        self.mod = load_puppet(sc, "B", react_from=3)
        self.u = self.mod.Player() if hasattr(self.mod, "Player") else self.mod.Puppet()

    def test_fires_at_an_enemy_beside_it_without_a_record(self):
        self.w.ents[30] = ["A", "conveyor", 5, 5]
        out = turn(self.mod, self.u, self.w, 20, 4)
        self.assertIn(("fire", 20, (5, 5)), self.w.log)
        self.assertIn("PUPPET_REACT", out)

    def test_recorded_shot_with_nobody_beside_it_does_not_fire(self):
        out = turn(self.mod, self.u, self.w, 20, 5)
        self.assertEqual(self.w.log, [])
        self.assertIn("PUPPET_FAIL", out)

    def test_own_team_is_not_a_target(self):
        self.w.ents[31] = ["B", "conveyor", 3, 4]
        turn(self.mod, self.u, self.w, 20, 4)
        self.assertEqual(self.w.log, [])

    def test_before_react_from_it_replays_the_record_only(self):
        self.w.ents[30] = ["A", "conveyor", 5, 5]
        turn(self.mod, self.u, self.w, 20, 2)
        self.assertEqual(self.w.log, [])


class Builder(unittest.TestCase):
    def test_blocked_move_repaths_around(self):
        w = World()
        w.ents[40] = ["B", "builder_bot", 2, 4]
        w.ents[50] = ["A", "harvester", 3, 4]          # our new harvester blocks the recorded step east
        sc = script({"5": {"40": [["move", 3, 4]]}, "6": {"40": [["move", 4, 4]]}},
                    [[0, "builder_bot", 2, 4, 40]], {"40": [[0, 2, 4], [5, 3, 4], [6, 4, 4]]})
        mod = load_puppet(sc, "B", react_from=3)
        u = mod.Puppet()
        out = turn(mod, u, w, 40, 5)
        self.assertIn("PUPPET_FAIL", out)                # next to a blocked goal: as near as it gets
        out = turn(mod, u, w, 40, 6)                     # destination (4, 4) is free: a detour step
        self.assertIn("PUPPET_REPATH", out)
        self.assertEqual(w.log[-1][0], "move")
        self.assertIn(w.log[-1][2], ((2, 3), (2, 5)))
        out = turn(mod, u, w, 40, 7)                     # lost, no recorded move: keeps walking to (4, 4)
        self.assertIn("catch-up", out)

    def test_baseline_moves_do_not_repath(self):
        w = World()
        w.ents[40] = ["B", "builder_bot", 2, 4]
        sc = script({"5": {"40": [["move", 3, 4]]}}, [[0, "builder_bot", 2, 4, 40]],
                    {"40": [[0, 2, 4], [5, 3, 4]]})
        mod = load_puppet(sc, "B", react_from=3)
        u = mod.Puppet()
        out = turn(mod, u, w, 40, 5)
        out += turn(mod, u, w, 40, 6)
        self.assertEqual(out, "")
        self.assertEqual(w.log, [("move", 40, (3, 4))])

    def test_failed_spike_build_is_retried_next_to_the_same_target(self):
        w = World()
        w.ents[40] = ["B", "builder_bot", 4, 3]
        w.ents[60] = ["A", "conveyor", 3, 4]             # the intended target, beside the recorded tile (4, 4)
        w.ents[61] = ["A", "builder_bot", 4, 4]          # our bot stands on the recorded tile
        sc = script({"5": {"40": [["build", "spike", 4, 4, 0]], "6": {}}}, [[0, "builder_bot", 4, 3, 40]],
                    {"40": [[0, 4, 3]]})
        sc["teams"]["B"]["6"] = {"40": [["heal", 4, 4]]}
        mod = load_puppet(sc, "B", react_from=3)
        u = mod.Puppet()
        out = turn(mod, u, w, 40, 5)
        self.assertIn("PUPPET_RETRY", out)
        built = [x for x in w.log if x[0] == "build"]
        self.assertEqual(len(built), 1)
        t = built[0][3]
        self.assertEqual(t, (3, 3))                               # the only builder-adjacent tile beside the target
        turn(mod, u, w, 40, 6)
        self.assertEqual(w.log[-1], ("heal", 40, t))             # its heals follow the moved spike


class Identity(unittest.TestCase):
    def test_new_id_takes_the_recorded_identity(self):
        w = World()
        w.ents[777] = ["B", "builder_bot", 6, 6]                  # the branch gave it another id
        sc = script({"9": {"41": [["move", 6, 5]]}}, [[0, "core", 7, 7, 1], [8, "builder_bot", 6, 6, 41]],
                    {"41": [[8, 6, 6], [9, 6, 5]]})
        mod = load_puppet(sc, "B", react_from=3)
        u = mod.Puppet()
        out = turn(mod, u, w, 777, 9)
        self.assertIn("PUPPET_MAP r9 777 -> 41", out)
        self.assertEqual(w.log, [("move", 777, (6, 5))])

    def test_no_match_far_away_stays_silent(self):
        w = World()
        w.ents[778] = ["B", "builder_bot", 0, 0]
        sc = script({"9": {"41": [["move", 6, 5]]}}, [[8, "builder_bot", 6, 6, 41]], {"41": [[8, 6, 6], [9, 6, 5]]})
        mod = load_puppet(sc, "B", react_from=3)
        u = mod.Puppet()
        out = turn(mod, u, w, 778, 9)
        self.assertIn("-> None", out)
        self.assertEqual(w.log, [])


class Modes(unittest.TestCase):
    def test_record_mode_has_no_reactions(self):
        d = tempfile.mkdtemp()
        sc = script({}, [[0, "spike", 4, 4, 20]])
        branch.write_puppet(sc, "B", d, mode="record")
        with open(os.path.join(d, "script.json")) as fh:
            data = json.load(fh)
        self.assertEqual(data["mode"], "record")
        self.assertNotIn("born", data)
        with self.assertRaises(ValueError):
            branch.write_puppet({"teams": {"B": {}}, "comm": {"B": []}}, "B", d, mode="react")


if __name__ == "__main__":
    unittest.main()
