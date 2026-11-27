"""Rule probes as regression tests: run each probe game on the local engine and assert the engine behaviour
recorded in rules/register.jsonl.

Usage (from anywhere):
  python3 -I -B rules/run_probes.py            # all probes, 4 games at a time
  python3 -I -B rules/run_probes.py -j 1 P08   # only some probes
  python3 -I -B rules/run_probes.py --list     # probe ids, games and register ids

The probes are listed in rules/probes/probes.json (id, bots, map, seed, env, check function, register ids). Each is
one `fcode run A B MAP --seed S --tle 10 --json --mark 0 --replay <tmp>` (41 runs in all, 3 of them are validator
rejections that end before round 0). Replays are written to a temporary directory that is deleted at
the end; nothing is written into the repo. The checks read the bots' stderr lines, the result JSON and the decoded
replay (tools/replay/decode.py, imported read-only).

Prints `PASS <probe> [register ids]` or `FAIL <probe> ...` with the failed expectations, and exits 1 on any FAIL.
Bots and maps: rules/probes/bots/, rules/probes/maps/ (copied from experiments/2026-11-19-rules-audit/ and
experiments/2026-11-19-rules-replication/; provenance in rules/README.md). A bot named `bots/_probe/<file>.py` in
probes.json is that repo file (P32-P40)."""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
BOTS = os.path.join(HERE, "probes", "bots")
MAPS = os.path.join(HERE, "probes", "maps")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


decoder = _load("replay_decode", os.path.join(ROOT, "tools", "replay", "decode.py"))
mapcodec = _load("mapcodec", os.path.join(ROOT, "tools", "mapgen", "mapcodec.py"))


# ---------------------------------------------------------------- one game

class Game:
    """Output of one probe run: stderr text, result JSON (or None), replay path, exit code."""

    def __init__(self, rc, out, err, replay):
        self.rc, self.out, self.err, self.replay_path = rc, out, err, replay
        self.res = None
        for ln in reversed(out.splitlines()):
            if ln.startswith("{"):
                self.res = json.loads(ln)
                break
        self._dec = None

    @property
    def dec(self):
        if self._dec is None:
            self._dec = decoder.decode(self.replay_path)
        return self._dec

    def events(self, kind=None):
        return [e for e in self.dec["events"] if kind is None or e[1] == kind]

    def replay_bytes(self):
        with open(self.replay_path, "rb") as f:
            return f.read()

    def lines(self, pat):
        rx = re.compile(pat)
        return [ln for ln in self.err.splitlines() if rx.search(ln)]


class Checks:
    def __init__(self, g):
        self.g = g
        self.fails = []
        self.n = 0

    def ok(self, cond, what):
        self.n += 1
        if not cond:
            self.fails.append(what)
        return cond

    def has(self, pat, what=None, n=None):
        """stderr has a line matching pat (or exactly n such lines)."""
        found = self.g.lines(pat)
        if n is None:
            return self.ok(bool(found), what or "stderr line /%s/" % pat)
        return self.ok(len(found) == n, (what or "stderr /%s/" % pat) + ": want %d lines, got %d" % (n, len(found)))

    def hasnot(self, pat, what=None):
        found = self.g.lines(pat)
        return self.ok(not found, (what or "no stderr line /%s/" % pat) + (": got %r" % found[:1] if found else ""))

    def text(self, pat, what):
        """multi-line regex over the whole stderr."""
        return self.ok(re.search(pat, self.g.err, re.S | re.M) is not None, what)

    def res(self, **kw):
        r = self.g.res or {}
        for k, v in kw.items():
            self.ok(r.get(k) == v, "result %s == %r (got %r)" % (k, v, r.get(k)))


# ---------------------------------------------------------------- checks per probe
# Each check is named after the register ids it covers. Expected values are the ones the probes printed on fcode 2.6.0
# (experiments/2026-11-19-rules-audit/out/, experiments/2026-11-19-rules-replication/*/out/).

def c_audit_g1(c):
    c.has(r"^PX r=0 A core#- pos=\(2,4\) hp=500/500 Ti=500 .*scale=100\.0 units=1 ", "R-SCALE-02/R-UNIT-02: scale 100.0, units=1 with only the core")
    fp = c.g.lines(r"^PX r=0 A core#- own footprint:")
    c.ok(fp and all("(%d,%d)=empty bld[core A hp500]" % t in fp[0] for t in ((2, 4), (2, 5), (3, 4), (3, 5))),
         "R-CORE-01: core at get_position (2,4) covers (2..3,4..5)")
    nt = c.g.lines(r"^PX r=0 A core#- nearby_tiles\(2\) = ")
    tiles = re.findall(r"\((\d+), (\d+)\)", nt[0].split(" = ", 1)[1]) if nt else []
    c.ok(sorted((int(x), int(y)) for x, y in tiles) == [(x, y) for x in range(1, 5) for y in range(3, 7)], "R-CORE-02: get_nearby_tiles(2) from the core = 16 tiles x1..4 y3..6")
    c.has(r"^PX r=0 A core#- can_spawn tiles n=12: ", "R-CORE-02: can_spawn on 12 ring tiles")
    c.has(r"^PX r=0 A core#- spawned idx 0 id 906681840 at \(4,3\)", "R-CORE-08: first builder id 906681840 at seed 1")
    c.hasnot(r"^PX r=0 A builder_bot", "R-CORE-03: no builder runs in its spawn round")
    c.has(r"^PX r=1 A builder_bot#0 first run pos=\(4,3\)", "R-CORE-03: builder spawned at r0 first runs at r1")
    c.has(r"^PX r=1 A core#- spawned idx 1 .* scale 140\.0 units 3", "R-SCALE-01: two builders -> 140%")
    c.has(r"^PX r=1 A builder_bot#0 built harvester at \(4,4\) returned=\d+ cost=28 Ti 434->406 scale=145\.0",
          "R-SCALE-01/R-BLD-03: harvester cost floor(20*1.40)=28 after two builders; build returns an int id")
    c.has(r"^PX r=3 A builder_bot#0 at \(3,3\) dir south: \(3,4\)=empty bld\[core A hp500\] can_move=False is_tile_passable=False",
          "R-CORE-04: own core tile is not passable")
    c.has(r"on ore \(8,8\)=ore_titanium: conveyor=True splitter=True barrier=True mine=True gunner=True sentinel=True launcher=True spike=True harvester=True",
          "R-BLD-01: every building type can be built on an ore tile")
    c.has(r"^PX r=8 A builder_bot#1 built harvester at \(7,1\)", "R-HAR-03: isolated harvester built at r8")
    c.has(r"^PX r=10 A builder_bot#1 built conveyor at \(6,1\) facing west", "R-HAR-03: conveyor placed at r10")
    c.has(r"^PX r=11 A builder_bot#1 conveyor \(6,1\) stored=ResourceType\.TITANIUM", "R-HAR-03: stack on the conveyor at r11 (not r12)")
    plus = [int(m.group(1)) for ln in c.g.lines(r"^PX r=\d+ B core#- Ti \d+ -> \d+ \(\+10\)") for m in [re.match(r"PX r=(\d+)", ln)]]
    c.ok(plus and all(r % 4 == 0 for r in plus) and {4, 12, 16} <= set(plus),
         "R-PASS-01: B (no delivery) gets +10 only at rounds divisible by 4 (got %s)" % plus[:6])
    c.res(win_condition="titanium_collected", a_titanium_collected=2500, b_titanium_collected=0)
    c.ok((c.g.res or {}).get("a_titanium", 0) > 5000, "R-TIE-01: stored titanium (incl. passive) is not counted as collected")
    c.has(r"^PX r=999 A core#- Ti=\d+ units=3 ", "R-UNIT-01: A has 3 units (core + 2 builders) at the end")
    c.res(a_units=2)


def c_audit_g2(c):
    c.has(r"^PX r=0 A core#- spawned idx 0 id 906681840 ", "R-CORE-08: same first id as g1 (same seed)")
    c.has(r"vision at \(6,1\): get_nearby_tiles n=48, in-bounds tiles with d2<=20 n=48", "R-VIS-01: visible tiles = geometric count despite the wall")
    c.has(r"behind wall: is_in_vision\(8,1\)=True \(8,1\)=empty", "R-VIS-01: tile behind the wall is in vision")
    c.has(r"after move to \(7,6\): acd=0 mcd=1 can_act=True can_move\(N\)=False can_build_barrier\(S\)=False", "R-ACT-01: moving blocks building this round")
    c.has(r"^PX r=13 A builder_bot#2 after build: acd=1 .*can_move\(N\)=False can_move\(W\)=False can_destroy\(S\)=True", "R-ACT-01/R-DES-01: building blocks moving; destroy still allowed")
    c.has(r"^PX r=13 A builder_bot#2 destroy\('\(7,7\)',\) -> None", "R-DES-01: destroy in the same round as a build (no action cooldown)")
    c.has(r"after destroy of own barrier: Ti 382->382", "R-DES-01: destroy is free")
    c.has(r"destroyed own conveyor \(1,8\) holding ResourceType\.TITANIUM: Ti 376->376 scale 166\.0->165\.0",
          "R-CNV-01/R-DES-01: no refund for the carried stack; scale contribution removed")
    c.has(r"own-bot tile \(7,5\)=empty bot\[A hp40\]: can_build conveyor=True barrier=False mine=False gunner=False spike=False launcher=False harvester=False",
          "R-BLD-02: only a conveyor can be built under an own bot")
    c.has(r"enemy-bot tile \(8,5\)=empty bot\[B hp40\]: can_build conveyor=True barrier=False", "R-BLD-02: ... and under an enemy bot")
    c.has(r"conveyor built under own bot", "R-BLD-02: build under own bot succeeded")
    c.has(r"enemy bot alone attack: before \(8,5\)=empty bot\[B hp40\] \| can_fire=False", "R-ATK-02: builder cannot attack a bot")
    c.has(r"enemy bot on enemy conveyor #1 attack: before \(8,4\)=empty bld\[conveyor B hp20\] bot\[B hp40\] \| can_fire=True \| after \(8,4\)=empty bld\[conveyor B hp18\] bot\[B hp40\] \| Ti 429->427",
          "R-ATK-02/R-SCALE-03: attack hits the conveyor under the bot for 2, costs 2 Ti")
    c.has(r"^PX r=17 A builder_bot#2 built conveyor .* scale=167\.0", "R-SCALE-03: A's scale was 167% before the r36 attack")
    c.has(r"own barrier tile \(6,4\)=empty bld\[barrier A hp30\]: can_build conveyor=False barrier=False mine=False", "R-BLD-04: nothing (mine included) on a tile with a building")
    c.has(r"own barrier attack: before \(6,4\)=empty bld\[barrier A hp30\] \| can_fire=True \| after \(6,4\)=empty bld\[barrier A hp28\]",
          "R-ATK-01: builder attack damages its own building")
    c.has(r"moved onto own mine: hp=40", "R-MIN-05: own mine does not hurt own builder")
    c.has(r"next round on own mine, still alive", "R-MIN-05")
    c.res(win_condition="harvesters", a_titanium_collected=0, b_titanium_collected=0)


def c_audit_g3(c):
    c.has(r"^PX r=6 A core#- voltium=10 ammo=0 can_convert\(all\)=True -> voltium=0 ammo=20 .*second convert same round: can_convert\(1\)=False",
          "R-AMMO-01: 2 ammo per voltium, one convert per round")
    c.has(r"gunner_target=Position\(x=7, y=8\) can_fire per tile \(7\.\.9,8\)=\[True, False, False\] .*\(7,8\)=empty bld\[conveyor A hp20\] \| \(8,8\)=empty bld\[barrier B hp30\]",
          "R-GUN-01/R-TUR-01: gunner line stops at the own conveyor and targets it")
    c.text(r"gunner#G FIRED at \(7,8\): ammo 120->116.*?\n\s+before \(7,8\)=empty bld\[conveyor A hp20\][^\n]*\n\s+after\s+\(7,8\)=empty bld\[conveyor A hp13\]",
           "R-TUR-01: gunner damages own conveyor 20->13")
    for kind, facing, n in (("gunner", "east", 3), ("gunner", "southeast", 2), ("sentinel", "east", 5), ("sentinel", "southeast", 4)):
        c.has(r"pattern %s facing %s from \(6,1\): n=%d " % (kind, facing, n), "R-TUR-02: %s %s reaches %d tiles" % (kind, facing, n))
    c.has(r"^PX r=13 A sentinel#S can_fire per tile \(7\.\.11,1\)=\[True, True, True, True, True\] .*\(8,1\)=empty \| .*\(11,1\)=empty$",
          "R-SEN-02: can_fire True on empty tiles of the line")
    c.text(r"^PX r=13 A sentinel#S FIRED at \(9,1\): ammo 40->30 acd=2[^\n]*\n\s+before[^\n]*\n\s+after\s+\(7,1\)=empty bld\[barrier A hp30\] \| \(8,1\)=empty \| \(9,1\)=empty bld\[barrier B hp12\] \| \(10,1\)=empty bot\[B hp40\]",
           "R-SEN-01: only the target tile (9,1) is hit; own barrier before and enemy bot behind untouched; reload 2")
    c.text(r"^PX r=17 A sentinel#S FIRED at \(9,1\): ammo 40->30[^\n]*\n\s+before [^\n]*\(9,1\)=empty \|", "R-SEN-02: firing at an empty tile spends 10 ammo")
    c.has(r"after rotate: dir=northeast Ti 578->568 acd=1 ", "R-ROT-01: rotate costs 10 Ti and uses the action cooldown")
    c.res(win_condition="harvesters", a_titanium_collected=0, b_titanium_collected=0)


def c_audit_g4(c):
    want = [("(11,3) d2=25 diagonal to enemy core", "True"), ("(11,4) d2=26 orthogonal to enemy core", "True"),
            ("(11,5) d2=29 out of range", "False"), ("(8,1) own conveyor", "True"), ("(9,2) own barrier", "False"),
            ("(8,2) own bot standing", "False"), ("(5,2) own mine", "True"), ("(5,4) own spike", "False"),
            ("(7,3) empty adjacent", "True"), ("(7,4) enemy bot standing", "False")]
    for tgt, v in want:
        c.has(r"can_launch\(own bot \(5,3\) -> %s\) = %s " % (re.escape(tgt), v), "R-LAU-02: throw to %s = %s" % (tgt, v))
    c.has(r"can_fire\('\(7,3\)',\) RAISED GameError: Use can_launch\(\) for launchers", "R-LAU-01: can_fire on a launcher raises GameError")
    c.has(r"after launch: acd=1 .*dst \(11,4\)=empty bot\[A hp40\] \| can_launch again same round \(7,4\)->\(7,3\)=False", "R-LAU-04: one throw per round")
    c.has(r"^PX r=21 A builder_bot#0 hit enemy core at \(12,4\): hp 500->498", "R-ATK-03: builder hits enemy core for 2")
    c.has(r"^PX r=30 A builder_bot#2 pos=\(10, 3\) hp=40 acd=0 mcd=0 can_act=True", "R-LAU-03: a bot thrown before its turn acts in the same round")
    c.has(r"after throwing the enemy bot onto own mine: src \(7,4\)=empty \| mine tile \(5,2\)=empty", "R-MIN-06: enemy bot thrown onto own mine dies, mine gone")
    for r, a, b in ((8, 40, 28), (12, 28, 16), (16, 16, 4)):
        c.text(r"^PX r=%d A spike#K FIRED: acd=4[^\n]*\n\s+before \(5,5\)=empty bot\[B hp%d\]\n\s+after\s+\(5,5\)=empty bot\[B hp%d\]" % (r, a, b),
               "R-SPK-01: spike 12 dmg, reload 4 (r%d %d->%d)" % (r, a, b))
    c.res(a_units=5, a_buildings=3, b_units=0)


def c_audit_g5eco(c):
    c.ok(c.g.dec["header"].get("game_mode") == 1, "R-MAP-03: map loaded with game_mode 1 (got %r)" % c.g.dec["header"].get("game_mode"))
    c.has(r"empty tile, all build types \(6,3\)=empty: can_build conveyor=True barrier=True mine=True gunner=True spike=True launcher=True",
          "R-MAP-03: game_mode 1 blocks no build")
    c.has(r"launch\('\(5,3\)', '\(10,3\)'\) -> None", "R-MAP-03: launcher throws in game_mode 1")
    c.has(r"can_launch\(\(5,3\)->\(11,3\)\) = True d2=25", "R-LAU-02: throw radius 26 from the launcher")
    c.has(r"can_launch\(\(5,3\)->\(12,3\)\) = False d2=36", "R-LAU-02")
    c.has(r"next to enemy core: before \(12,4\)=empty bld\[core B hp500\] can_fire=True after \(12,4\)=empty bld\[core B hp498\]",
          "R-MAP-03: builder damages the enemy core in game_mode 1")


def _stored_width(name):
    return mapcodec.read(os.path.join(MAPS, name + ".map26"))["width"]


def c_audit_g5ecopit2(c):
    c.ok(c.g.dec["header"].get("game_mode") == 1, "R-MAP-03: game_mode 1")
    c.ok(_stored_width("m3ecopit2") == 16, "R-MAP-02: map file stores width 16")
    c.has(r"^PX r=0 A core#- pos=\(2, 4\) map=18x10 pit=\('x', 8, 2\) pit_crossable=True", "R-MAP-02: engine board is 16+2=18 wide")
    c.has(r"can_launch\(\(5,3\)->\(8,3\)\) = False d2=4 .*\(8,3\)=void", "R-PIT-05: no throw onto void")
    c.has(r"after: units=3 dst \(10,3\)=empty bot\[A hp40\]", "R-PIT-03: bot thrown over a 2-wide pit lands")
    c.has(r"next to enemy core: before \(14,4\)=empty bld\[core B hp500\] can_fire=True after \(14,4\)=empty bld\[core B hp498\]", "R-MAP-03")


def c_audit_g5pit3(c):
    c.ok(_stored_width("m3pit3") == 16, "R-MAP-02: map file stores width 16")
    c.has(r"^PX r=0 A core#- pos=\(2, 4\) map=19x10 pit=\('x', 8, 3\) pit_crossable=False", "R-MAP-02: engine board is 19 wide")
    c.has(r"can_launch\(\(5,3\)->\(11,3\)\) = True d2=25 pit_separates\(launcher,target\)=True", "R-PIT-04: the throw over a 3-wide pit is legal")
    c.has(r"after: units=2 dst \(11,3\)=empty", "R-PIT-04: the thrown bot is lost")
    c.ok(len(c.g.events("pit_fall")) == 1, "R-PIT-04: one pit_fall event in the replay (got %d)" % len(c.g.events("pit_fall")))


def _combat(g):
    """fire/damage/remove events without entity ids: [round, kind, team, kind, x, y, ...]."""
    out = []
    for e in g.events():
        if e[1] == "fire":
            out.append(tuple(e))
        elif e[1] in ("damage", "remove"):
            out.append((e[0], e[1]) + tuple(e[3:]))
    return out


F1_W4 = [(8, "fire", "A", "sentinel", 7, 1, 12, 1), (8, "damage", "B", "barrier", 12, 1, -18, 12),
         (10, "fire", "A", "sentinel", 7, 1, 12, 1), (10, "damage", "B", "barrier", 12, 1, -18, -6), (10, "remove", "B", "barrier", 12, 1)]


def c_f1_w4(c, mode=1):
    h = c.g.dec["header"]
    c.ok(h.get("game_mode") == mode and (h.get("pit") or {}).get("width") == 4, "map game_mode %d, pit width 4 (got %r %r)" % (mode, h.get("game_mode"), h.get("pit")))
    c.ok(_combat(c.g) == F1_W4, "R-PIT-01: sentinel kills the barrier just past a 4-wide pit at r8, r10 (got %r)" % _combat(c.g)[:6])
    c.has(r"A GUNNER id\d+ pos Position\(x=7, y=2\) facing Direction\.EAST vision_r2 13 attackable \[\(8, 2\), \(9, 2\), \(10, 2\)\]",
          "R-PIT-02: gunner reaches 3 tiles, all void here")
    c.ok(not [e for e in c.g.events("fire") if e[3] == "gunner"], "R-PIT-02: gunner never fires across a 4-wide pit")
    c.has(r"pit \('x', 8, 4\) pit_crossable False", "R-PIT-01: pit_crossable() is False")


def c_f1_std(c):
    c_f1_w4(c, mode=0)


def c_f1_w2(c):
    h = c.g.dec["header"]
    c.ok(h.get("game_mode") == 1 and (h.get("pit") or {}).get("width") == 2, "game_mode 1, pit width 2")
    gun = [e for e in c.g.events("fire") if e[3] == "gunner"]
    c.ok(len(gun) == 5 and all(tuple(e[4:8]) == (8, 2, 11, 2) for e in gun), "R-PIT-02: 5 gunner shots (8,2)->(11,2) over a 2-wide pit (got %d)" % len(gun))
    c.ok((15, "remove", "B", "barrier", 11, 2) in _combat(c.g), "R-PIT-02: barrier (11,2) removed at r15")
    c.has(r"A GUNNER id\d+ pos Position\(x=8, y=2\) .*attackable \[\(9, 2\), \(10, 2\), \(11, 2\)\]", "R-PIT-02: gunner reaches 3 tiles")


def c_f1_w5(c):
    h = c.g.dec["header"]
    c.ok(h.get("game_mode") == 1 and (h.get("pit") or {}).get("width") == 5, "game_mode 1, pit width 5")
    c.has(r"A SENTINEL id\d+ pos Position\(x=7, y=1\) .*attackable \[\(8, 1\), \(9, 1\), \(10, 1\), \(11, 1\), \(12, 1\)\]", "R-PIT-01: sentinel line ends inside a 5-wide pit")
    c.ok(not c.g.events("fire") and not c.g.events("damage"), "R-PIT-01: no shot across a 5-wide pit in 1000 rounds")
    c.res(b_buildings=3)


def c_f2_core(c):
    c.res(winner="B", turns=4, win_condition="core_destroyed")
    rm = [e for e in c.g.events("remove") if e[4] == "core"]
    c.ok(rm == [[3, "remove", 1, "A", "core", 2, 2]], "R-CORE-05/R-CORE-08: A core (id 1) removed at r3 (got %r)" % rm)
    c.ok(not [e for e in c.g.events("damage") if e[4] == "core"], "R-CORE-05: the core took no damage before removal")
    c.has(r"^\[corecrash\] team=Team\.A BUILDER id=\d+ round=3 alive", "R-CORE-05: the rest of round 3 still runs")
    c.has(r"^\[idle\] team=Team\.B CORE id=2 round=3 alive", "R-CORE-08: B core id 2")
    c.has(r"^RuntimeError: F2 probe", "the traceback is on stderr")
    raw = c.g.replay_bytes()
    c.ok(b"RuntimeError" not in raw and b"Traceback" not in raw, "R-EXC-01: no traceback text in the replay")
    c.ok(not c.g.events("stdout_error"), "R-EXC-01: no stdout_error event in the replay")


def c_f2_builder(c):
    c.res(turns=1000, win_condition="coinflip")
    rm = c.g.events("remove")
    c.ok(len(rm) == 1 and rm[0][0] == 3 and rm[0][4] == "builder_bot" and rm[0][3] == "A", "R-CORE-06: only the A builder removed, at r3 (got %r)" % rm)
    c.res(a_units=0, a_buildings=1)


def c_f3(c):
    c.has(r"A SENTINEL phase 1 target E5 \(5, 4\) .*can_fire \{'E5': True, 'own6': True, 'own7': True, 'en8': True, 'en9': True, 'x10_outrange': False, 'off_line\(5,3\)': False\}",
          "R-SEN-02/R-TUR-01: can_fire True on empty, own and enemy line tiles; False off-line and out of range")
    c.has(r"A SENTINEL FIRED at E5 \(5, 4\) ammo 60 -> 50", "R-SEN-02: shot at an empty tile costs 10 ammo")
    fires = c.g.events("fire")
    dmg = c.g.events("damage")
    c.ok(len(fires) >= 6, "sentinel fired (got %d)" % len(fires))
    bad = []
    for e in dmg:
        if e[4] == "conveyor":
            same = [f for f in fires if f[0] == e[0] and (f[6], f[7]) == (e[5], e[6])]
            if not same:
                bad.append(e)
    c.ok(not bad, "R-SEN-01: every conveyor damage is on a fired-at tile (off-target hits: %r)" % bad[:3])
    c.ok(all(e[7] == -18 for e in dmg if e[4] == "conveyor"), "R-SEN-01: 18 damage per hit")
    c.ok(not [e for e in dmg if e[0] == 11], "R-SEN-02: the r11 shots at empty tiles damaged nothing")
    own = [f for f in fires if f[0] == 20 and f[2] == "A" and tuple(f[6:8]) == (7, 4)]
    c.ok(own and any(e[0] == 20 and e[3] == "A" and (e[5], e[6]) == (7, 4) for e in dmg), "R-TUR-01: A sentinel destroys its own conveyor (7,4) at r20")


def c_f4(c):
    dmg = c.g.events("damage")
    fires = c.g.events("fire")
    own_g = [e for e in dmg if e[3] == "A" and e[4] == "barrier" and (e[5], e[6]) == (5, 5)]
    c.ok(len(own_g) >= 3 and all(e[7] == -7 for e in own_g), "R-TUR-01: A gunner hits own barrier (5,5) for 7 (got %d hits)" % len(own_g))
    c.ok(any(f[2] == "A" and f[3] == "gunner" and tuple(f[6:8]) == (5, 5) for f in fires), "R-TUR-01: the shooter is A's gunner")
    own_s = [e for e in dmg if e[3] == "A" and e[4] == "barrier" and (e[5], e[6]) == (6, 7)]
    c.ok([e[7] for e in own_s] == [-18, -18], "R-TUR-01: A sentinel hits own barrier (6,7) for 18 twice (got %r)" % own_s)
    c.ok(any(e[1] == "remove" and e[3] == "A" and (e[5], e[6]) == (6, 7) for e in c.g.events("remove")), "R-TUR-01: own barrier destroyed")
    c.has(r"GUNNER at Position\(x=3, y=5\) .*own_barrier .*same_team=True hp=30 .*can_fire=True gunner_target=Position\(x=5, y=5\)", "R-TUR-01: can_fire True, target = own barrier")


def _f5(g):
    """Port of experiments/2026-11-19-rules-replication/F5_conveyor_steal/analyze.py: distinct stack ids seen per slot."""
    ours, ours2, enemy, sink = {}, {}, {}, {}
    first_enemy = None
    for line in g.err.splitlines():
        m = re.match(r"F5 r=(\d+) role=(\S+) id=\d+ OBS (.*)", line)
        if not m:
            continue
        r, role, rest = int(m.group(1)), m.group(2), m.group(3)
        kv = dict(x.split("=", 1) for x in rest.split())
        if role.startswith("victim"):
            if kv["enemy"].startswith("CONVEYOR:enemy") and first_enemy is None:
                first_enemy = r
            for k, dct in (("ours", ours), ("ours2", ours2), ("enemy", enemy)):
                s = kv.get(k, "nob").split(":")[-1]
                if s not in ("None", "nob", "nv"):
                    dct.setdefault(s, r)
        else:
            s = kv["sink"].split(":")[-1]
            if s not in ("None", "nob", "nv"):
                sink.setdefault(s, r)
    fe = first_enemy if first_enemy is not None else 10 ** 9
    steal = lambda d: sum(1 for r in d.values() if r >= fe)  # noqa: E731
    return {"first_enemy": first_enemy, "ours": steal(ours), "ours2": steal(ours2), "enemy": steal(enemy), "sink": len(sink)}


def c_f5_drain(c):
    s = _f5(c.g)
    c.ok(s["first_enemy"] is not None, "enemy conveyor appeared next to the harvester")
    c.ok(s["enemy"] >= 40 and abs(s["ours"] - s["enemy"]) <= 1, "R-HAR-04: 1:1 split own vs enemy conveyor (got %r)" % s)
    c.ok(s["sink"] >= 40, "R-HAR-04: stolen stacks reach the thief's core (got %d)" % s["sink"])
    r = c.g.res or {}
    c.ok(r.get("b_titanium_collected", 0) >= 400 and r.get("a_titanium_collected", 0) >= 400,
         "R-HAR-04/R-CNV-02: both cores credited as collected (got a %r b %r)" % (r.get("a_titanium_collected"), r.get("b_titanium_collected")))


def c_f5_deadend(c):
    s = _f5(c.g)
    c.ok(s["enemy"] == 1 and s["ours"] >= 90, "R-HAR-04: a dead-end enemy conveyor takes one stack, then nothing (got %r)" % s)
    c.res(b_titanium_collected=0)


def c_f5_facing(c):
    s = _f5(c.g)
    c.ok(s["first_enemy"] is not None and s["enemy"] == 0 and s["ours"] >= 90,
         "R-CNV-03/R-CNV-04: a conveyor whose output faces the harvester takes nothing; own rate unchanged (got %r)" % s)
    c.res(b_titanium_collected=0)


def c_f5_two(c):
    s = _f5(c.g)
    v = (s["ours"], s["ours2"], s["enemy"])
    c.ok(min(v) >= 25 and max(v) - min(v) <= 1, "R-HAR-04: 1/3 each with two own conveyors + one enemy (got %r)" % s)


def c_f6(c):
    c.has(r"^R13 PROBER .*T@6,6\[empty=True barrier=False fire=True bid=None pass=True nearby_ids_on_tile=\[\]\]",
          "R-MIN-01: enemy mine tile: empty, passable, no id, not in nearby, but can_build_barrier False and can_fire True")
    c.has(r"^R13 PROBER .*N@7,5\[empty=True barrier=True fire=False bid=None", "R-MIN-01: control empty tile reads barrier=True fire=False")
    hits = [e for e in c.g.events("damage") if e[4] == "mine" and (e[5], e[6]) == (6, 6)]
    c.ok([e[7] for e in hits] == [-2, -2, -2] and [e[8] for e in hits] == [3, 1, -1], "R-MIN-02: three builder hits of 2 on HP 5 (got %r)" % hits)
    c.ok(any(e[1] == "remove" and e[4] == "mine" and (e[5], e[6]) == (6, 6) for e in c.g.events("remove")), "R-MIN-02: mine removed")
    c.has(r"^R90 PROBER fired at T hit#1 ti 666->664", "R-MIN-02: a hit costs 2 Ti")
    sp = [e for e in c.g.events("damage") if e[0] == 120 and e[4] == "mine"]
    rm = [e for e in c.g.events("remove") if e[0] == 120 and e[4] == "mine"]
    c.ok(len(sp) == 8 and all(e[7] == -12 for e in sp) and len(rm) == 8, "R-MIN-03: one spike strike removes 8 mines (got %d dmg %d removed)" % (len(sp), len(rm)))
    c.has(r"^R4 PROBER spike-view 5,0:e=True,f=True,b=None 6,0:e=True,f=True,b=None 7,0:e=True,f=True,b=None 5,1:e=True,f=True,b=None 7,1:e=True,f=True,b=None 5,2:e=True,f=True,b=None 6,2:e=True,f=True,b=None 7,2:e=True,f=True,b=None",
          "R-MIN-04: spike can_fire True on all 8 tiles before any mine exists")
    c.has(r"empty-control fire test at .* can_fire=False fire\(\) raised GameError", "R-MIN-01: builder fire() at a truly empty tile raises GameError")
    c.has(r"MINE/\d+/hp5", "R-API-01: EntityType.MINE exists")


def _collected_rises(g, team):
    prev, out = 0, []
    for row in g.dec["rounds"]:
        v = row[team]["titanium_collected"]
        if v != prev:
            out.append((row["r"], v - prev))
        prev = v
    return out


def c_f7_pulse(c):
    rises = _collected_rises(c.g, "A")
    c.ok(rises[:3] == [(1, 10), (2, 10), (3, 10)], "R-HAR-02: each rebuilt harvester delivers in its build round (got %r)" % rises[:4])
    d = c.g.lines(r"^F7 bot r=\d+ mode=pulse ti_start=\d+ .*ti_after_destroy=")
    free = [ln for ln in d if re.search(r"ti_start=(\d+) .*ti_after_destroy=\1 ", ln)]
    c.ok(len(d) >= 30 and len(free) == len(d), "R-DES-01: destroy refunds and costs nothing (%d of %d)" % (len(free), len(d)))
    c.ok(all("hcost=25 " in ln and "hcost_after_destroy=24 " in ln for ln in d[:5]), "R-DES-01: destroy removes the +5% scale")
    c.ok(all("can_build=True" in ln.split("ti_after_destroy")[1] for ln in d[:5]), "R-DES-01: rebuild in the same round (destroy uses no cooldown)")
    r = c.g.res or {}
    c.ok(r.get("a_titanium_collected", 10 ** 9) < 2500 and r.get("a_titanium", 10 ** 9) < 100, "R-CLM-05: naive pulsing ends below a kept harvester (got %r)" % r.get("a_titanium_collected"))
    c.res(b_titanium_collected=0)


def c_f7_static(c):
    rises = _collected_rises(c.g, "A")
    c.ok(rises[:3] == [(1, 10), (5, 10), (9, 10)], "R-HAR-02: first stack in the build round r1, then every 4 (got %r)" % rises[:4])
    c.res(a_titanium_collected=2500, b_titanium_collected=0, win_condition="titanium_collected")


def c_f7_smart(c):
    r = c.g.res or {}
    c.ok(r.get("a_titanium_collected", 0) > r.get("b_titanium_collected", 0) == 2500 and r.get("a_titanium", 10 ** 9) < r.get("b_titanium", 0),
         "R-CLM-05: restricted pulsing beats a kept harvester on collected, at a stored cost (got a %r/%r b %r/%r)" % (
             r.get("a_titanium_collected"), r.get("a_titanium"), r.get("b_titanium_collected"), r.get("b_titanium")))


def c_f7_far(c):
    c.res(a_titanium_collected=0, b_titanium_collected=0)
    pl = [e for e in c.g.events("place") if e[3] == "A" and e[4] == "harvester"]
    c.ok(len(pl) >= 50, "R-HAR-03: many harvesters built with no neighbour, none delivered (built %d)" % len(pl))


def c_store(c):
    c.has(r"^ST r=0 A core map 34x10 ", "R-MAP-01: the engine runs a 34-wide map")
    c.has(r"^ST r=2 A core wrote 13=1; same-turn read store\[13\]=0", "R-STORE-02: a write is not visible in the same turn")
    c.has(r"^ST r=2 A builder_bot wrote 13=2, 14=111, 14=222; core hp=500 can_heal\(core tile\)=False", "R-CORE-07: can_heal False on a full-HP core")
    c.has(r"^ST r=3 A core store\[12\]=0 store\[13\]=2 store\[14\]=222", "R-STORE-02: the later unit's and the later write's value remains")
    c.has(r"^ST r=4 A builder_bot write_store\(12, 4294967295\) accepted", "R-STORE-01: 2**32-1 accepted")
    c.has(r"^ST r=4 A builder_bot write_store\(12, 4294967296\) raised OverflowError", "R-STORE-01: 2**32 raises OverflowError")
    c.has(r"^ST r=4 A builder_bot write_store\(12, -1\) raised OverflowError", "R-STORE-01: -1 raises OverflowError")
    c.has(r"^ST r=5 A core store\[12\]=4294967295 ", "R-STORE-01")


def c_sandbox(c):
    c.has(r"^LAB r=0 A core id=1 first run", "R-CORE-08: A core id 1")
    c.has(r"^LAB r=0 B core id=2 first run", "R-CORE-08: B core id 2")
    c.has(r"^LAB r=0 A core id=1 spawned bot id=906681840 ", "R-CORE-08: first builder id at seed 1")
    c.has(r"^LAB r=1 A builder_bot id=906681840 first run", "R-CORE-03: first run the round after the spawn")
    c.has(r"^LAB r=4 A builder_bot id=906681840 the previous run\(\) did not reach its end", "R-CPU-01: the time cut ended run() mid-loop")
    c.hasnot(r"id=\d+ caught |left the loop normally", "R-CPU-01: the cut is not caught by except Exception")
    c.has(r"diagonal move raised GameError", "R-MOV-01: diagonal move raises GameError")
    c.has(r"off-map query raised GameError: Position out of bounds", "R-VIS-02: off-map query raises GameError")
    c.has(r"off-map query raised GameError: Position out of vision range", "R-VIS-02: unseen query raises GameError")
    c.has(r"^LAB r=7 A builder_bot id=906681840 raising an uncaught ValueError now", "the builder raises at r7")
    c.hasnot(r"^LAB r=(8|9) A builder_bot id=906681840 ", "R-CORE-06: a unit whose run() raised never runs again")
    c.has(r"^LAB r=12 A core id=1 unit count at round 12: 1", "R-CORE-06: A's three raising builders are gone (core only)")
    c.has(r"^LAB r=12 B core id=2 unit count at round 12: 2", "R-CORE-06: B keeps its one builder that did not raise")


def c_val(msg):
    def f(c):
        c.ok(c.g.rc != 0 and c.g.res is None, "R-CPU-02: run rejected before the match (exit %d)" % c.g.rc)
        c.ok(msg in c.g.out + c.g.err, "R-CPU-02: message contains %r (got %r)" % (msg, (c.g.out + c.g.err).strip()[-200:]))
    f.expect_reject = True
    return f


def c_spk(c):
    """P30 (rules/probes/bots/spk): spike placement around cores, and what a spike strike hits."""
    c.has(r"^SK r=1 A own4x4 \(\d+,\d+\) can_build_spike=True", "R-SPK-02: a spike may be built inside my own core's 4x4 block")
    c.hasnot(r"^SK r=1 A own4x4 .*can_build_spike=False", "R-SPK-02: no own-4x4 tile refused")
    c.has(r"^SK r=\d+ A enemy4x4 inside \(7,8\) can_build_spike=False; outside cheb2 \(6,7\) can_build_spike=True",
          "R-SPK-02: refused on the enemy core's 4x4 block, allowed just outside it")
    c.has(r"^SK r=26 A spike fired at \(7,4\)", "spike struck at r26")
    c.has(r"^SK r=27 B pos=Position\(x=7, y=4\) bot_hp=28 conv\(7,4\)_hp=20 conv\(7,3\)_hp=8",
          "R-SPK-03: the bot standing on the conveyor takes the 12 and its conveyor none; the conveyor with no bot takes 12")


def c_heal(c):
    """P31 (rules/probes/bots/v3_heal, also rules/probes/check_heal.py): a heal is +4 HP for 1 Ti on an adjacent tile."""
    c.has(r"^HP r=\d+ heal can=True hp_before=16 hp_after=20 ti_before=(\d+) ti_after=", "R-HEAL-01: heal allowed, 16 -> 20 HP")
    ln = c.g.lines(r"^HP r=\d+ heal can=True")
    import re as _re
    m = _re.search(r"ti_before=(\d+) ti_after=(\d+)", ln[0]) if ln else None
    c.ok(m is not None and int(m.group(1)) - int(m.group(2)) == 1, "R-HEAL-01: the heal costs 1 Ti")
    c.has(r"^HP r=\d+ heal can=True hp_before=16", "R-ATK-01: two own-builder attacks took the own conveyor 20 -> 16")


def c_d1(c):
    """D1-01 (rules/probes/bots/d1; merged from rules/run_probes_d1.py for docs/selection-argument-3.md): a spike strike on
    enemy barriers (R-SPK-04), an enemy barrier's HP and a builder hit on it (R-BAR-01), spawning with the ring blocked
    (R-SPAWN-01)."""
    # enemy barrier HP as the other team reads it (doc:1376, doc:1704 say 30)
    c.has(r"^D1 r=\d+ A enemy barriers \(8,2\)=barrier B 30/30", "barrier HP: an enemy barrier reads 30/30 to the other team")
    # one spike strike hits every enemy barrier on its 8 surrounding tiles with no enemy bot on them, 12 each (R-SPK-03)
    c.has(r"^D1 r=21 A spike fired at \(8,2\)", "the spike strikes at r21 (built r20)")
    c.has(r"^D1 r=21 B own barriers hp \(8,2\)=30/30 \(8,3\)=30/30", "both barriers full before the strike")
    c.has(r"^D1 r=22 B own barriers hp \(8,2\)=18/30 \(8,3\)=18/30",
          "spike vs barrier: one strike takes 12 off the targeted barrier and off the other adjacent one (diagonal)")
    # builder attack on an enemy barrier: 2 a hit (doc:1016, R-ATK-02)
    c.has(r"^D1 r=33 B own barriers hp \(8,2\)=18/30 \(8,3\)=16/30", "builder hit 1: 18 -> 16")
    c.has(r"^D1 r=35 B own barriers hp \(8,2\)=18/30 \(8,3\)=12/30", "builder hits 2-3: 16 -> 12")
    # spawning with the ring blocked
    c.has(r"^D1 r=38 A ring can_spawn n=1 \[\(4, 2\)\] \| .*\(4,2\)=conveyor/B", "ring full: can_spawn only on the enemy conveyor tile")
    c.ok(all("barrier/B" in ln.split("|")[1] for ln in c.g.lines(r"^D1 r=38 A ring can_spawn")),
         "the other 11 ring tiles hold enemy barriers")
    c.has(r"^D1 r=38 A spawn_builder \(1,1\) holding barrier/B -> GameError Cannot spawn",
          "spawn on an enemy barrier ring tile raises GameError")
    c.has(r"^D1 r=38 A spawn_builder \(4,2\) holding conveyor/B -> spawned id \d+", "spawn on an enemy conveyor ring tile works")
    c.has(r"^D1 r=39 A ring can_spawn n=0 \[\]", "with the new bot standing on the conveyor tile no ring tile is free")


def _ec_common(c):
    """P32/P33 shared part (bots/_probe/enemy_core_hp.py): enemy core HP read by id 2 inside / outside vision."""
    c.has(r"^EC r=1 A A1 get_tile_building_id\(\(8,8\)\) out of vision -> GameError\(Position out of vision range\)",
          "R-VIS-02: an in-map tile outside vision raises GameError 'Position out of vision range'")
    for r, pos in ((1, "4,4"), (2, "5,4")):
        c.has(r"^EC r=%d A A1 pos=\(%s\) ecore_hp=GameError\(Entity out of vision range\) nearby=False vis \(8,8\):d2=\d+:out \(9,8\):d2=\d+:out \(8,9\):d2=\d+:out \(9,9\):d2=\d+:out" % (r, pos),
              "R-CORE-10: builder, no footprint tile in vision (r%d): get_hp(enemy core) raises 'Entity out of vision range'" % r)
    c.has(r"^EC r=3 A A1 pos=\(6,4\) ecore_hp=500/500 nearby=True vis \(8,8\):d2=20:in \(9,8\):d2=25:out \(8,9\):d2=29:out \(9,9\):d2=34:out",
          "R-CORE-10: builder with only the anchor tile in vision (d2 20) reads 500/500")
    c.has(r"^EC r=13 A A2 pos=\(4,11\) ecore_hp=500/500 nearby=True vis \(8,8\):d2=25:out \(9,8\):d2=34:out \(8,9\):d2=20:in \(9,9\):d2=29:out",
          "R-CORE-10: builder with only the non-anchor tile (8,9) in vision reads 500/500 and lists the core in get_nearby_buildings")
    c.has(r"^EC r=9 A S_far first run id \d+ vision_r2 32", "sentinel vision r2 32")
    far = c.g.lines(r"^EC r=\d+ A S_far pos=")
    c.ok(far and all("ecore_hp=GameError(Entity out of vision range) nearby=False" in ln for ln in far),
         "R-CORE-10: sentinel with the footprint at d2 37..53 (> 32): get_hp raises every round (%d lines)" % len(far))
    c.has(r"^EC r=14 A S_near pos=\(4,10\) ecore_hp=500/500 nearby=True", "R-CORE-10: sentinel with the footprint in vision reads 500/500")
    # a builder hit (R-ATK-03) is visible at once to the attacker and to every unit that runs after it in the round
    c.has(r"^EC r=20 A A1 attack \(8,8\) can_fire=True -> ecore_hp=498/500", "R-CORE-11: the attacker reads 498 right after its hit")
    c.has(r"^EC r=20 B B1 own core id 2 hp=498/500 can_heal\(\(8,9\)\)=True", "R-CORE-11: B1 (runs after A1) sees 498 in the same round")
    c.has(r"^EC r=20 A S_near pos=\(4,10\) ecore_hp=498/500", "R-CORE-10/R-CORE-11: the sentinel sees the hit in the same round")
    c.has(r"^EC r=20 B core own_hp=500/500", "R-CORE-11: B core (runs before A1) still reads 500 in r20")
    c.has(r"^EC r=21 B core own_hp=498/500", "R-CORE-11: ... and 498 in r21")
    c.has(r"^EC r=24 A A1 attack \(8,8\) can_fire=True -> ecore_hp=490/500", "five hits: 500 -> 490")
    full = c.g.lines(r"^EC r=(\d|1\d) B B1 own core id 2 hp=500/500 can_heal")
    c.ok(len(full) == 19 and all(ln.endswith("can_heal((8,9))=False") for ln in full),
         "R-CORE-07: B1 next to its full core r1..r19: can_heal False (got %d lines)" % len(full))
    c.has(r"^EC r=25 A A1 can_heal\(\(8,8\)\) on the damaged enemy core = False", "R-HEAL-03: can_heal False on a damaged enemy core")


def c_ec_read(c):
    """P32 (bots/_probe/enemy_core_hp.py, ECH_PART=read): reading the enemy core's HP; B never heals."""
    _ec_common(c)
    c.has(r"^EC r=40 A S_near pos=\(4,10\) ecore_hp=490/500", "no heal: the enemy core stays at 490")
    c.hasnot(r"^EC r=\d+ B B1 heal", "no heal in this part")
    c.res(winner="B", turns=41, win_condition="resigned")


def c_ec_heal(c):
    """P33 (bots/_probe/enemy_core_hp.py, ECH_PART=heal): in which round the reader sees the enemy's heal of its core.
    Run order every round: A core, B core, A1, B1 (the healer), A2, S_far, S_near."""
    _ec_common(c)
    c.has(r"^EC r=26 A A1 pos=\(7,8\) ecore_hp=490/500", "R-CORE-11: A1 (runs before the healer) reads 490 in r26")
    c.has(r"^EC r=26 B B1 healed core hp 490->494 Ti (\d+)->", "R-HEAL-01: heal 490 -> 494")
    ln = c.g.lines(r"^EC r=26 B B1 healed core hp 490->494 Ti")
    m = re.search(r"Ti (\d+)->(\d+)", ln[0]) if ln else None
    c.ok(m is not None and int(m.group(1)) - int(m.group(2)) == 1, "R-HEAL-01: the heal costs 1 Ti")
    c.has(r"^EC r=26 A A2 pos=\(4,11\) ecore_hp=494/500", "R-CORE-11: A2 (runs after the healer) reads 494 in the same round")
    c.has(r"^EC r=26 A S_near pos=\(4,10\) ecore_hp=494/500", "R-CORE-11: the sentinel (runs after the healer) reads 494 in the same round")
    c.has(r"^EC r=27 A A1 pos=\(7,8\) ecore_hp=494/500", "R-CORE-11: A1 reads 494 one round later")
    c.has(r"^EC r=27 B core own_hp=494/500", "R-CORE-11: B core reads its healed HP one round later")
    ln = c.g.lines(r"^EC r=30 B B1 healed core hp 498->500 Ti")
    m = re.search(r"Ti (\d+)->(\d+)", ln[0]) if ln else None
    c.ok(m is not None and int(m.group(1)) - int(m.group(2)) == 1, "R-HEAL-02: a heal at 498/500 gives 500 (+2, capped) and still costs 1 Ti")
    c.has(r"^EC r=31 B B1 own core id 2 hp=500/500 can_heal\(\(8,9\)\)=False", "R-CORE-07: can_heal False again at 500/500")
    c.has(r"^EC r=31 B B1 heal with can_heal False -> GameError\(Cannot heal\)", "R-CORE-07: heal on a full core raises GameError")
    c.has(r"^EC r=34 A A1 attack \(8,8\) can_fire=True -> ecore_hp=498/500", "r34: hit 500 -> 498")
    c.has(r"^EC r=34 B B1 healed core hp 498->500", "r34: the healer, later in the round, restores 500")
    c.has(r"^EC r=34 A A2 pos=\(4,11\) ecore_hp=500/500", "R-CORE-11: units after the healer never see the hit of r34")
    c.has(r"^EC r=34 A S_near pos=\(4,10\) ecore_hp=500/500", "R-CORE-11: the sentinel never sees the hit of r34")
    c.has(r"^EC r=35 B core own_hp=500/500", "R-CORE-11: nor does B core in r35")
    c.res(winner="B", turns=41, win_condition="resigned")


# P34-P37: bots/_probe/los_scale_vision.py (LS_PART) on rules/probes/maps/los16x12.map26 (rules/probes/src/mk_los16.py).

def _ls_common(c):
    c.hasnot(r"^LS .* uncaught ", "no probe unit raised")
    c.res(winner="B", win_condition="resigned")


def _hits(c, kind="damage"):
    """{(x, y): [hp deltas]} of the replay's damage events, or [(round, x, y)] of its fire events."""
    if kind == "fire":
        return [(e[0], e[6], e[7]) for e in c.g.events("fire")]
    out = {}
    for e in c.g.events("damage"):
        out.setdefault((e[5], e[6]), []).append(e[7])
    return out


def c_ls_sen(c):
    """P34 (LS_PART=sen): a Sentinel's shot past a wall tile, past two wall tiles, past own and enemy conveyors."""
    _ls_common(c)
    c.has(r"^LS r=\d+ A sentinel\(1,6\) ammo=\d+ can_act=True can_fire \(2,6\):True \(3,6\):True \(4,6\):True \(5,6\):True \(6,6\):True "
          r"line \(2,6\)=empty \| \(3,6\)=wall \| \(4,6\)=empty bld\[barrier B hp30\]",
          "R-SEN-03: can_fire True on every line tile, the wall tile and the barrier behind it included")
    c.has(r"^LS r=\d+ A sentinel\(1,6\) fire \(4,6\) -> ok ammo (\d+)->\d+; after line \(2,6\)=empty \| \(3,6\)=wall \| \(4,6\)=empty bld\[barrier B hp12\]",
          "R-SEN-03: the shot past the wall hits the barrier for 18 (30 -> 12)")
    c.has(r"^LS r=\d+ A sentinel\(1,11\) ammo=\d+ can_act=True can_fire \(2,11\):True \(3,11\):True \(4,11\):True .* "
          r"line \(2,11\)=wall \| \(3,11\)=wall \| \(4,11\)=empty bld\[barrier B hp30\]",
          "R-SEN-03: two walls in a row, the first next to the sentinel: can_fire True behind them")
    c.has(r"^LS r=\d+ A sentinel\(1,11\) fire \(4,11\) -> ok .*\(4,11\)=empty bld\[barrier B hp12\]",
          "R-SEN-03: the shot past two walls hits the barrier for 18")
    c.has(r"^LS r=\d+ A sentinel\(1,8\) ammo=\d+ can_act=True can_fire \(2,8\):True \(3,8\):True \(4,8\):True .* "
          r"line \(2,8\)=empty bld\[conveyor A hp20\] \| \(3,8\)=empty bld\[conveyor B hp20\] \| \(4,8\)=empty bld\[barrier B hp30\]",
          "R-SEN-03: own and enemy conveyor in front: can_fire True on the barrier behind")
    c.has(r"^LS r=\d+ A sentinel\(1,8\) fire \(4,8\) -> ok .*after line \(2,8\)=empty bld\[conveyor A hp20\] \| "
          r"\(3,8\)=empty bld\[conveyor B hp20\] \| \(4,8\)=empty bld\[barrier B hp12\]",
          "R-SEN-03/R-SEN-01: the barrier behind the conveyors takes 18, the conveyors nothing")
    wall = c.g.lines(r"^LS r=\d+ A sentinel\(1,6\) fire \(3,6\) -> ok ammo (\d+)->(\d+); after line \(2,6\)=empty \| \(3,6\)=wall \| \(4,6\)=empty bld\[barrier B hp12\]")
    m = re.search(r"ammo (\d+)->(\d+)", wall[0]) if wall else None
    c.ok(m is not None and int(m.group(1)) - int(m.group(2)) == 10, "R-SEN-03: a shot at the wall tile is accepted and spends 10 ammo (got %r)" % wall[:1])
    hits = _hits(c)
    c.ok(hits == {(4, 6): [-18], (4, 8): [-18], (4, 11): [-18]},
         "R-SEN-03: replay damage only on the three targets, -18 each (got %r)" % hits)
    c.ok(sorted((x, y) for _, x, y in _hits(c, "fire")) == [(3, 6), (4, 6), (4, 8), (4, 11)], "four sentinel shots in the replay")


def c_ls_gun(c):
    """P35 (LS_PART=gun): a Gunner's line at a wall tile and at an enemy building."""
    _ls_common(c)
    c.has(r"^LS r=\d+ A gunner\(1,10\) ammo=\d+ can_act=True can_fire \(2,10\):False \(3,10\):False \(4,10\):False gunner_target=None "
          r"line \(2,10\)=empty \| \(3,10\)=wall \| \(4,10\)=empty bld\[barrier B hp30\]",
          "R-GUN-02: wall on the line: get_gunner_target None, can_fire False on the empty tile before, the wall and the barrier behind")
    c.has(r"^LS r=\d+ A gunner\(1,10\) fire \(4,10\) -> GameError\(Cannot fire\) ammo (\d+)->\1; after line .*\(4,10\)=empty bld\[barrier B hp30\]",
          "R-GUN-02: fire at the barrier behind the wall raises GameError, no ammo spent, no damage")
    c.has(r"^LS r=\d+ A gunner\(1,4\) ammo=\d+ can_act=True can_fire \(2,4\):True \(3,4\):False \(4,4\):False gunner_target=\(2,4\) "
          r"line \(2,4\)=empty bld\[conveyor B hp20\] \| \(3,4\)=empty bld\[barrier B hp30\] \| \(4,4\)=empty$",
          "R-GUN-01/R-GUN-02: an enemy conveyor in front is the target; can_fire False on the barrier behind")
    c.has(r"^LS r=\d+ A gunner\(1,4\) fire \(3,4\) -> GameError\(Cannot fire\) ammo (\d+)->\1; after line .*\(3,4\)=empty bld\[barrier B hp30\]",
          "R-GUN-01: fire past the enemy conveyor raises GameError, no ammo spent")
    c.has(r"^LS r=\d+ A gunner\(1,4\) fire \(2,4\) -> ok ammo (\d+)->\d+; after line \(2,4\)=empty bld\[conveyor B hp13\] \| \(3,4\)=empty bld\[barrier B hp30\]",
          "the gunner's own target takes 7")
    hits = _hits(c)
    c.ok(hits == {(2, 4): [-7]}, "R-GUN-02: replay damage only on (2,4), -7 (got %r)" % hits)
    c.ok([(x, y) for _, x, y in _hits(c, "fire")] == [(2, 4)], "one gunner shot in the replay")


def _ls_scale(c, team):
    """{round: scale percent} from the LS core lines of team."""
    out = {}
    for ln in c.g.lines(r"^LS r=\d+ %s core scale=" % team):
        m = re.match(r"^LS r=(\d+) %s core scale=([\d.]+) " % team, ln)
        out[int(m.group(1))] = float(m.group(2))
    return out


def c_ls_scale(c):
    """P36 (LS_PART=scale): A's cost scale when B destroys A's buildings (launcher by a sentinel, gunner and barrier by a
    builder), against A's own destroy() of a gunner. Cores run first in a round, so a change in round r shows in r+1."""
    _ls_common(c)
    a, b = _ls_scale(c, "A"), _ls_scale(c, "B")
    removes = [(e[0], e[4], e[5], e[6]) for e in c.g.events("remove") if e[3] == "A" and e[4] != "core"]
    c.ok(sorted(removes) == [(17, "launcher", 7, 10), (22, "gunner", 5, 7), (31, "gunner", 7, 5), (50, "barrier", 7, 8)],
         "A loses launcher (r17, B sentinel), own gunner (r22, destroy), gunner (r31) and barrier (r50, B builder) (got %r)" % removes)
    c.has(r"^LS r=17 B sentinel\(10,10\) fire \(7,10\) launcher hp 12->GameError\(Entity out of vision range\)", "B's sentinel kills the launcher in r17")
    c.has(r"^LS r=31 B builder attack \(7,5\) gunner hp 1->GameError\(Entity out of vision range\) tile_building=None", "B's builder kills the gunner in r31")
    c.has(r"^LS r=50 B builder attack \(7,8\) barrier hp 2->GameError\(Entity out of vision range\) tile_building=None", "B's builder kills the barrier in r50")
    c.has(r"^LS r=0 A core scale=100\.0 ", "R-SCALE-02: 100.0 before anything is built")
    c.has(r"^LS r=22 A builder destroyed own \(5,7\): scale 161\.0->141\.0 ", "R-DES-01 control: own destroy of a gunner takes 20 off at once")
    for r, kind, before, after in ((17, "launcher", 151.0, 141.0), (31, "gunner", 141.0, 121.0), (50, "barrier", 121.0, 120.0)):
        c.ok(a.get(r) == before and a.get(r + 1) == after,
             "R-SCALE-04: enemy kill of A's %s in r%d: A scale %r -> %r (got %r -> %r)" % (kind, r, before, after, a.get(r), a.get(r + 1)))
        c.ok(b.get(r) == b.get(r + 1) == 145.0, "R-SCALE-04: B's scale unchanged by its kill of the %s (got %r -> %r)" % (kind, b.get(r), b.get(r + 1)))
    c.has(r"^LS r=32 A core scale=121\.0 gunner_cost=24 barrier_cost=3 ", "R-SCALE-04: the costs follow (gunner 28 -> 24 after the gunner kill)")
    c.ok(a.get(max(a)) == 120.0, "A ends at 120.0 (only its builder left)")


def c_ls_vision(c):
    """P37 (LS_PART=vision): the Core's vision radius is measured from its 2x2 footprint (any tile), not the anchor."""
    _ls_common(c)
    c.has(r"^LS r=0 A core vision_r2 36 nearby_tiles 65 ",
          "R-CORE-12: get_nearby_tiles() has 65 tiles (footprint d2 <= 36; the anchor would give 48, the centre 56)")
    want = "(5,2):in/listed (7,2):in/listed (8,2):in/listed (9,2):out/unlisted (6,5):in/listed (1,8):in/listed (0,8):out/unlisted"
    vis = c.g.lines(r"^LS r=\d+ A core vis ")
    c.ok(vis and all((" vis %s |" % want) in ln for ln in vis),
         "R-CORE-12: is_in_vision and get_nearby_tiles agree with the footprint on every round (%d lines)" % len(vis))
    pos = {}
    for ln in c.g.lines(r"^LS r=\d+ B builder end of turn at "):
        m = re.match(r"^LS r=(\d+) B builder end of turn at \((\d+),(\d+)\)", ln)
        pos[int(m.group(1))] = (int(m.group(2)), int(m.group(3)))
    seen = {}
    for ln in vis:
        r = int(re.match(r"^LS r=(\d+) ", ln).group(1))
        p = pos.get(r - 1)
        if p is None:
            continue
        listed = ("builder_bot:B:(%d,%d)" % p) in ln
        gerr = "GameError(Entity out of vision range)" in ln
        seen.setdefault(p, []).append((listed, gerr))
    c.ok(len(seen.get((8, 2), [])) >= 6 and all(l for l, _ in seen[(8, 2)]),
         "R-CORE-12: the enemy builder on (8,2) (footprint d2 36, anchor 50) is in get_nearby_entities every round (got %r)" % seen.get((8, 2)))
    c.ok(len(seen.get((9, 2), [])) >= 6 and not any(l for l, _ in seen[(9, 2)]),
         "R-CORE-12: on (9,2) (footprint d2 49) it is not listed (got %r)" % seen.get((9, 2)))
    c.ok(any(g for _, g in seen.get((9, 2), [])), "R-CORE-12: get_hp of its known id raises out of vision while it stands on (9,2)")
    c.ok(seen.get((6, 5)) and all(l for l, _ in seen[(6, 5)]), "R-CORE-12: on (6,5) (footprint d2 25, anchor 41) it is listed")
    c.has(r"^LS r=\d+ A core vis .* known id\d+ hp=40 pos=\(8,2\)$", "R-CORE-12: get_hp reads 40 while it stands on (8,2)")
    for f, n in (("get_nearby_entities", 1), ("get_nearby_tiles", 65)):
        c.has(r"^LS r=0 A core %s\(36\) -> %d ids/tiles$" % (f, n), "R-VIS-03: %s(36) (= vision r2) works" % f)
        for d in (37, 400):
            c.has(r"^LS r=0 A core %s\(%d\) -> GameError\(dist_sq exceeds vision radius\)$" % (f, d),
                  "R-VIS-03: %s(%d) raises GameError" % (f, d))


# P38-P40: bots/_probe/spike_conv_scale.py (SC_PART) on rules/probes/maps/dev_open12.map26 (docs/selection-argument-6.md
# 5.5, P-S6-1..3). Run order in a round: A core, B core, A1, B1, B2, then the spikes in the order they were built.

def _sc_common(c):
    c.hasnot(r"^SC .* uncaught ", "no probe unit raised")
    c.res(winner="B", win_condition="resigned")


def c_sc_first(c):
    """P38 (SC_PART=first): in which round a newly built Spike first strikes an adjacent enemy bot."""
    _sc_common(c)
    c.has(r"^SC r=4 A A1 built spike S1 id \d+ at \(5,5\) \(B1 on its diagonal \(6,6\)\)", "S1 built in r4 with B1 already on (6,6)")
    c.hasnot(r"^SC r=4 A spike", "R-SPK-05: a spike does not run in the round it is built")
    c.has(r"^SC r=5 A spike\(5,5\) first run id \d+ cooldown=0 can_act=True ", "R-SPK-05: first run the next round, cooldown 0, can_act True")
    c.has(r"^SC r=5 A spike\(5,5\) fire \(6,6\) -> ok None strike 1; after \(6,6\)=bld\[-\] bot\[B hp28\] cooldown=4$",
          "R-SPK-05: first strike in r5 (the round after build_spike), 40 -> 28, cooldown 4 after it")
    for r, cd in ((6, 3), (7, 2), (8, 1)):
        c.has(r"^SC r=%d A spike\(5,5\) cooldown=%d can_act=False can_fire\(6,6\)=False enemy_bot_there=True" % (r, cd),
              "R-SPK-01: r%d cooldown %d, can_fire False with the enemy still there" % (r, cd))
    c.has(r"^SC r=9 A spike\(5,5\) fire \(6,6\) -> ok None strike 2; after \(6,6\)=bld\[-\] bot\[B hp16\]", "R-SPK-01: second strike 4 rounds later (r9), 28 -> 16")
    c.has(r"^SC r=5 B B1 pos=\(6,6\) hp=40 ", "B1 runs before S1 in r5: still 40")
    c.has(r"^SC r=6 B B1 pos=\(6,6\) hp=28 ", "B1 reads 28 in r6")
    c.has(r"^SC r=10 A A1 built spike S2 id \d+ at \(5,8\) \(no enemy near", "S2 built in r10 with no enemy near")
    c.has(r"^SC r=11 A spike\(5,8\) first run id \d+ cooldown=0 can_act=True ", "R-SPK-05: S2 first run r11")
    idle = c.g.lines(r"^SC r=1[1-6] A spike\(5,8\) cooldown=")
    c.ok(len(idle) == 6 and all("cooldown=0 can_act=True can_fire(5,9)=True enemy_bot_there=False" in ln for ln in idle),
         "R-SPK-05: idle S2 r11..r16: cooldown 0, can_act True, can_fire True on the empty tile (got %d lines)" % len(idle))
    c.has(r"^SC r=16 B B2 pos=\(5,10\) ", "B2 one tile away in r16")
    c.has(r"^SC r=17 B B2 pos=\(5,9\) hp=40 on_target=True", "B2 steps next to S2 in r17")
    c.has(r"^SC r=17 A spike\(5,8\) fire \(5,9\) -> ok None strike 1; after \(5,9\)=bld\[-\] bot\[B hp28\]",
          "R-SPK-05: S2, idle since r11, strikes in the round the enemy arrives (r17)")
    places = [(e[0], e[4], e[5], e[6]) for e in c.g.events("place") if e[4] == "spike"]
    c.ok(places == [(4, "spike", 5, 5), (10, "spike", 5, 8)], "replay: spikes placed r4 (5,5), r10 (5,8) (got %r)" % places)
    c.ok(sorted(_hits(c, "fire")) == [(5, 6, 6), (9, 6, 6), (17, 5, 9)], "replay: strikes r5, r9 (S1) and r17 (S2) (got %r)" % _hits(c, "fire"))
    dmg = sorted((e[0], e[5], e[6], e[7]) for e in c.g.events("damage"))
    c.ok(dmg == [(5, 6, 6, -12), (9, 6, 6, -12), (17, 5, 9, -12)], "replay: damage -12 in r5, r9, r17 (got %r)" % dmg)


def c_sc_conv(c):
    """P39 (SC_PART=conv): a builder next to / on an enemy conveyor tile; our spike's strike on the enemy conveyor under our bot."""
    _sc_common(c)
    c.has(r"^SC r=8 A A1 on enemy conveyor \(6,4\) from \(5,4\): can_build_conveyor=False can_build_splitter=False "
          r"can_build_barrier=False can_build_mine=False can_build_spike=False can_build_launcher=False can_build_gunner=False "
          r"can_build_sentinel=False can_destroy=False \| \(6,4\)=bld\[conveyor B hp20\] bot\[-\]",
          "R-BLD-06: every can_build_* is False on an enemy conveyor tile, and can_destroy too")
    c.has(r"^SC r=8 A A1 build_spike\(\(6,4\)\) -> GameError\(Cannot build spike\); build_conveyor\(\(6,4\),N\) -> "
          r"GameError\(Cannot build conveyor\); Ti (\d+)->\1 \| \(6,4\)=bld\[conveyor B hp20\]",
          "R-BLD-06: build_spike / build_conveyor there raise GameError, no Ti spent, the conveyor stays")
    c.has(r"^SC r=10 A A1 at \(5,5\): is_tile_passable\(\(6,5\)\)=True can_move\(EAST\)=True \| \(6,5\)=bld\[conveyor B hp20\] bot\[-\]",
          "R-MOV-02: an enemy conveyor tile is passable, can_move True")
    c.has(r"^SC r=10 A A1 move\(EAST\) -> ok None; pos=\(6,5\) \| \(6,5\)=bld\[conveyor B hp20\] bot\[A hp40\]",
          "R-MOV-02: the builder stands on the enemy conveyor, which stays (hp 20)")
    c.has(r"^SC r=11 A A1 standing on \(6,5\) \| \(6,5\)=bld\[conveyor B hp20\] bot\[A hp40\] \| \(6,4\):spike=False,barrier=False "
          r"\(7,5\):spike=True,barrier=True \(6,6\):spike=True,barrier=True \(5,5\):spike=True,barrier=True \(6,5\):spike=False,barrier=False$",
          "R-BLD-05: on the enemy conveyor, can_build True on the empty neighbours, False on the enemy conveyor next to it and on its own tile")
    c.has(r"^SC r=11 A A1 built spike S id \d+ at \(7,5\) while standing on the enemy conveyor \(6,5\): scale 120\.0->130\.0",
          "R-BLD-05: a spike is built from the enemy conveyor tile")
    c.has(r"^SC r=12 A spike\(7,5\) fire \(6,4\) -> ok None strike 1; after \(6,4\)=bld\[conveyor B hp8\] bot\[-\] "
          r"\(6,5\)=bld\[conveyor B hp8\] bot\[A hp40\]",
          "R-SPK-06: the strike takes 12 off the enemy conveyor under our own builder; the builder takes nothing")
    hits = _hits(c)
    c.ok(hits == {(6, 4): [-12], (6, 5): [-12]}, "R-SPK-06: replay damage only on the two enemy conveyors, -12 each (got %r)" % hits)
    c.ok(not [e for e in c.g.events("damage") if e[4] == "builder_bot"], "R-SPK-06: no builder takes damage")
    c.has(r"^SC r=13 A A1 still at \(6,5\) hp=40 ", "A1 still on the enemy conveyor at full HP")


def _sc_scale(c, team):
    """{round: (scale, spike cost, units)} from the SC core lines of team."""
    out = {}
    for ln in c.g.lines(r"^SC r=\d+ %s core scale=" % team):
        m = re.match(r"^SC r=(\d+) %s core scale=([\d.]+) spike_cost=(\d+) units=(\d+)" % team, ln)
        out[int(m.group(1))] = (float(m.group(2)), int(m.group(3)), int(m.group(4)))
    return out


def c_sc_scale(c):
    """P40 (SC_PART=scale): A's cost scale when B's builder destroys A's Spike, against A's own destroy() of a Spike."""
    _sc_common(c)
    a, b = _sc_scale(c, "A"), _sc_scale(c, "B")
    c.has(r"^SC r=3 A A1 built spike id \d+ at \(5,5\): scale 120\.0->130\.0 spike_cost=26$", "SA: +10 (120 -> 130), spike cost 26")
    c.has(r"^SC r=4 A A1 built spike id \d+ at \(6,4\): scale 130\.0->140\.0 spike_cost=28$", "SB: +10 (130 -> 140)")
    c.has(r"^SC r=5 A A1 destroyed own spike \(6,4\): scale 140\.0->130\.0 spike_cost=26$", "R-DES-01 control: own destroy of a spike takes 10 off at once")
    att = c.g.lines(r"^SC r=\d+ B B1 attack \(5,5\) spike hp ")
    c.ok(len(att) == 20 and all(re.search(r"Ti (\d+)->(\d+)", ln) and int(re.search(r"Ti (\d+)->(\d+)", ln).group(1)) - int(re.search(r"Ti (\d+)->(\d+)", ln).group(2)) == 2 for ln in att),
         "R-ATK-02: 20 builder hits of 2 Ti each kill the 40 HP spike (got %d)" % len(att))
    c.has(r"^SC r=34 B B1 attack \(5,5\) spike hp 2->GameError\(Entity out of vision range\) tile_building=None ", "B's builder kills SA in r34")
    removes = [(e[0], e[4], e[5], e[6]) for e in c.g.events("remove") if e[3] == "A" and e[4] != "core"]
    c.ok(removes == [(5, "spike", 6, 4), (34, "spike", 5, 5)], "A loses SB (r5, own destroy) and SA (r34, B builder) (got %r)" % removes)
    c.ok(a.get(34) == (130.0, 26, 3) and a.get(35) == (120.0, 24, 2),
         "R-SCALE-05: enemy kill of A's spike in r34: A scale 130 -> 120, spike cost 26 -> 24, units 3 -> 2 (got %r -> %r)" % (a.get(34), a.get(35)))
    c.ok(set(v[0] for r, v in b.items() if r >= 1) == {120.0}, "R-SCALE-05: B's scale stays 120.0 (got %r)" % sorted(set(v[0] for v in b.values())))
    c.has(r"^SC r=35 A A1 watch \(5,5\)=None scale=120\.0 spike_cost=24$", "A1 (runs before B1) reads 120.0 the round after the kill")
    c.ok(a.get(max(a)) == (120.0, 24, 2), "A ends at 120.0 (only its builder left)")


# P41-P44: rules/probes/bots/mine_q/main.py (MQ_PART) on rules/probes/maps/los16x12.map26 (rules/probe-mines-2026-11-26.md).

def _mq_common(c):
    c.hasnot(r"^MQ .* uncaught ", "no probe unit raised")
    c.res(winner="B", win_condition="resigned")


def c_mq_enemy(c):
    """P41 (MQ_PART=enemy): an enemy builder next to / onto our hidden mines."""
    _mq_common(c)
    c.has(r"^MQ r=17 A builder\(3,3\) own view (\(6,[3-8]\)=bld\[mine A hp5\] bot\[-\] ?){6}$", "six own mines stand on (6,3)..(6,8) before B acts")
    allf = (r"is_tile_empty=True bid=None passable=True \| can_conveyor=False can_splitter=False can_barrier=False can_mine=False "
            r"can_spike=False can_launcher=False can_gunner=False can_sentinel=False can_destroy=False can_fire=True$")
    for y in range(3, 9):
        c.has(r"^MQ r=\d+ B builder\(12,3\) T\(6,%d\) B-view: %s" % (y, allf),
              "R-MIN-07: enemy builder next to our mine (6,%d): looks empty and passable, every can_build_* and can_destroy False, can_fire True" % y)
        c.has(r"^MQ r=\d+ B builder\(12,3\) control \(8,%d\) empty tile, B-view: is_tile_empty=True bid=None passable=True \| can_conveyor=True "
              r"can_splitter=True can_barrier=True can_mine=True can_spike=True can_launcher=True can_gunner=True can_sentinel=True can_destroy=False can_fire=False$" % y,
              "control: a really empty neighbour tile reads every can_build_* True")
    for y, what in ((3, "spike"), (4, "barrier"), (5, "mine"), (6, "conveyor"), (7, "gunner")):
        c.has(r"^MQ r=\d+ B builder\(12,3\) build_%s\(\(6,%d\)\) -> GameError\(Cannot build %s\); Ti (\d+)->\1 scale 120\.0->120\.0 \| B-view after "
              r"is_tile_empty=True bid=None passable=True \| \(6,%d\)=bld\[-\] bot\[-\]$" % (what, y, what, y),
              "R-MIN-07: build_%s on our mine tile raises GameError, no Ti spent, no scale change" % what)
    own = c.g.lines(r"^MQ r=\d+ A builder\(3,3\) own view ")
    c.ok(len(own) == 2 and "(6,8)=bld[-] bot[-]" in own[-1] and own[-1].count("mine A hp5") == 5,
         "R-MIN-07: A sees only two own-view changes: six mines, then five (all five untouched by B's builds; got %d lines)" % len(own))
    c.has(r"^MQ r=\d+ B builder\(12,3\) at \(7,3\) hp=40 ", "B walked along x=7 (orthogonally next to (6,y), diagonally next to (6,y+-1))")
    c.hasnot(r"^MQ r=\d+ B builder\(12,3\) .* hp=(?!40\b)", "R-MIN-08: B's builder keeps hp 40 on every (7,y), next to up to three mines")
    c.has(r"^MQ r=\d+ B builder\(12,3\) walking WEST onto \(6,8\): can_move=True$", "R-MIN-08: can_move onto the hidden mine tile is True (no tell)")
    c.hasnot(r"^MQ r=\d+ B builder\(12,3\) move\(WEST\) ->", "R-MIN-08: code after move() onto the mine does not run (turn ends, doc:1286)")
    ev = [e for e in c.g.events() if e[1] in ("damage", "remove") and (e[5], e[6]) == (6, 8)]
    c.ok([(e[1], e[4], e[7] if e[1] == "damage" else None) for e in ev] == [("remove", "mine", None), ("damage", "builder_bot", -40), ("remove", "builder_bot", None)],
         "R-MIN-08 / R-MIN-06: stepping onto the mine: mine removed, builder -40 and removed (got %r)" % ev)
    others = [e for e in c.g.events() if e[1] in ("damage", "remove") and e[4] in ("mine", "builder_bot") and (e[5], e[6]) != (6, 8)]
    c.ok(not others, "R-MIN-08: no other mine or builder was hit (got %r)" % others)
    c.has(r"^MQ r=\d+ A builder\(3,3\) own view .*\(6,3\)=bld\[mine A hp5\] bot\[-\] \(6,4\)=bld\[mine A hp5\] bot\[-\] \(6,5\)=bld\[mine A hp5\] bot\[-\] "
          r"\(6,6\)=bld\[mine A hp5\] bot\[-\] \(6,7\)=bld\[mine A hp5\] bot\[-\] \(6,8\)=bld\[-\] bot\[-\]$", "A sees the stepped-on mine gone, the five others standing")


def c_mq_destroy(c):
    """P42 (MQ_PART=destroy): destroy our own mine and build on the tile in the same round."""
    _mq_common(c)
    c.has(r"^MQ r=2 A builder\(3,3\) stage 1 before: \(3,4\)=bld\[mine A hp5\] bot\[-\] can_act=True cooldown=0 Ti=(\d+) scale=121\.0 can_destroy=True$", "own mine on (3,4), can_act True")
    c.has(r"^MQ r=2 A builder\(3,3\) destroy\(3,4\) -> ok None; \(3,4\)=bld\[-\] bot\[-\] can_act=True cooldown=0 Ti (\d+)->\1 scale 121\.0->120\.0$",
          "R-DES-01: destroy of an own mine: gone at once, can_act still True, cooldown 0, no Ti, scale -1")
    c.has(r"^MQ r=2 A builder\(3,3\) same round: can_build_barrier=True$", "R-DES-01: can_build_barrier True on the freed tile, same round")
    c.has(r"^MQ r=2 A builder\(3,3\) build_barrier\(3,4\) -> ok \d+; \(3,4\)=bld\[barrier A hp30\] bot\[-\] can_act=False cooldown=1 Ti (\d+)->(\d+) scale 120\.0->121\.0$",
          "R-DES-01: build_barrier on the freed tile, same round, works")
    c.has(r"^MQ r=4 A builder\(3,3\) destroy\(4,3\) -> ok None; \(4,3\)=bld\[-\] bot\[-\] can_act=True cooldown=0 Ti (\d+)->\1 scale 122\.0->121\.0$", "second mine: same")
    c.has(r"^MQ r=4 A builder\(3,3\) build_mine\(4,3\) -> ok \d+; \(4,3\)=bld\[mine A hp5\] bot\[-\] can_act=False cooldown=1 ", "R-DES-01: a new mine on the same tile, same round")
    c.has(r"^MQ r=5 A builder\(3,3\) next round: \(3,4\) \(3,4\)=bld\[barrier A hp30\] bot\[-\] \| \(4,3\) \(4,3\)=bld\[mine A hp5\] bot\[-\]$", "both rebuilt buildings stand next round")


def c_mq_gun(c):
    """P43 (MQ_PART=gun): our own mine on a Gunner's line."""
    _mq_common(c)
    c.has(r"^MQ r=17 A gunner ammo=\d+ can_act=True target=\(4,4\) can_fire \(2,4\):False \(3,4\):False \(4,4\):True \| \(2,4\)=bld\[-\] bot\[-\] \| \(3,4\)=bld\[-\] bot\[-\] \| "
          r"\(4,4\)=bld\[barrier B hp30\] bot\[-\]$", "control: no mine on the line, the target is the enemy barrier (4,4)")
    c.has(r"^MQ r=18 A gunner ammo=\d+ can_act=True target=\(3,4\) can_fire \(2,4\):False \(3,4\):True \(4,4\):False \| \(2,4\)=bld\[-\] bot\[-\] \| "
          r"\(3,4\)=bld\[mine A hp5\] bot\[-\] \| \(4,4\)=bld\[barrier B hp30\] bot\[-\]$", "R-MIN-10: with our own mine on (3,4) the target is the mine, can_fire (4,4) False")
    c.has(r"^MQ r=18 A gunner fire\(\(4,4\)\) with the own mine on \(3,4\) -> GameError\(Cannot fire\); ammo (\d+)->\1 \| \(4,4\)=bld\[barrier B hp30\] bot\[-\]$",
          "R-MIN-10: fire((4,4)) behind our own mine raises GameError, no ammo spent, the barrier keeps 30")


def c_mq_spawn(c):
    """P44 (MQ_PART=spawn): our core spawns a builder onto a ring tile holding our own mine."""
    _mq_common(c)
    c.has(r"^MQ r=1 A builder\(3,3\) built mine on ring tile \(2,3\)", "mine on the ring tile (2,3)")
    c.has(r"^MQ r=2 A core own mine tile \(2,3\): \(2,3\)=bld\[mine A hp5\] bot\[-\] \| is_tile_empty=False bid=\d+ passable=True can_spawn=True ", "R-MIN-11: can_spawn True on our own mine tile")
    c.has(r"^MQ r=2 A core spawn_builder\(\(2,3\)\) -> ok \d+ \| \(2,3\)=bld\[mine A hp5\] bot\[A hp40\] \| Ti \d+->\d+ units 2->3 ", "R-MIN-11: spawn_builder onto our mine works, the bot stands there at 40 hp, the mine stays")
    c.has(r"^MQ r=5 A core after spawn: \(2,3\)=bld\[mine A hp5\] bot\[A hp40\] units=3$", "R-MIN-11: next round bot and mine still there, units 3")
    c.has(r"^MQ r=8 A builder\(2,3\) pos=\(2,3\) hp=40 sees \(2,3\)=bld\[mine A hp5\] bot\[A hp40\]$", "R-MIN-11: the spawned builder lives on, hp 40, mine untouched")
    c.ok(not [e for e in c.g.events() if e[1] in ("damage",)], "R-MIN-11: no damage event in the game")


def _lq_common(c):
    c.hasnot(r"^LQ .* uncaught ", "no probe unit raised")
    c.res(winner="B", win_condition="resigned")


def c_lq_pickup(c):
    """P45 (LQ_PART=pickup): which tiles an enemy launcher can pick our builder up from; same-round pickup of a bot that
    walks in (the bot was spawned before the launcher); the throw onto the launcher team's mine."""
    _lq_common(c)
    c.has(r"^LQ r=13 A builder\(3,3\) built launcher id \d+ at \(8, 6\)$", "launcher on (8,6), built r13")
    for t in ("10,6", "10,8", "10,7"):
        c.has(r"^LQ r=\d+ A launcher sees B bot on \(%s\) cheb=2 can_launch->\(6, 6\)=False can_launch->M\(8, 9\)=False$" % t,
              "R-LAU-05: no pickup from Chebyshev 2 (%s), both throw targets in range" % t)
    c.hasnot(r"^LQ r=\d+ A launcher sees B bot on \(\d+,\d+\) cheb=2 can_launch->\(6, 6\)=True", "R-LAU-05: can_launch is never True at Chebyshev 2")
    c.has(r"^LQ r=29 B builder\(12,3\) moved WEST to \(9,6\) cheb_to_L=1$", "B steps onto (9,6) (orthogonal neighbour) in r29")
    c.has(r"^LQ r=29 A launcher sees B bot on \(9,6\) cheb=1 can_launch->\(6, 6\)=True can_launch->M\(8, 9\)=True$",
          "R-LAU-05: orthogonal pickup; widening: the later-born launcher can pick up the bot in the round it walked in (r29)")
    c.has(r"^LQ r=3[0-2] A launcher sees B bot on \(9,6\) cheb=1 can_launch->\(6, 6\)=True", "R-LAU-05: a bot that ends its turns beside the launcher can be picked up every round")
    c.has(r"^LQ r=33 B builder\(12,3\) moved NORTH to \(9,5\) cheb_to_L=1$", "B steps onto (9,5) (diagonal neighbour) in r33")
    c.text(r"^LQ r=33 B builder\(12,3\) moved NORTH to \(9,5\)[^\n]*\n(?:LQ r=33 [^\n]*\n)*LQ r=33 A launcher sees B bot on \(9,5\) cheb=1 can_launch->\(6, 6\)=True can_launch->M\(8, 9\)=True\nLQ r=33 A launcher launch\(\(9,5\) -> M\(8, 9\)\) -> ok None",
           "R-LAU-05: diagonal pickup and throw in the round B walked in (B acts first: spawned earlier, doc:870)")
    ev = [e for e in c.g.events() if e[1] in ("damage", "remove") and e[0] == 33]
    c.ok([(e[1], e[3], e[4], e[5], e[6]) + ((e[7],) if e[1] == "damage" else ()) for e in ev] ==
         [("remove", "A", "mine", 8, 9), ("damage", "B", "builder_bot", 8, 9, -40), ("remove", "B", "builder_bot", 8, 9)],
         "R-MIN-06: thrown onto the launcher team's mine: mine removed, our builder -40 and removed (got %r)" % ev)
    c.res(b_units=0)


def c_lq_fresh(c):
    """P46 (LQ_PART=fresh): a launcher built in round r first runs in round r+1; an older bot beside it steps off first."""
    _lq_common(c)
    c.has(r"^LQ r=10 A builder\(3,3\) built launcher id \d+ at \(8, 6\), B builder on \(9,6\)$", "launcher built r10 beside B's builder")
    c.has(r"^LQ r=10 B builder\(12,3\) first sees an A launcher on \(8, 6\) next to me on \(9,6\): stays this round$", "B stays beside it in r10")
    c.hasnot(r"^LQ r=10 A launcher ", "R-LAU-06: the new launcher does not run in the round it is built")
    c.has(r"^LQ r=11 A launcher first run r11 cooldown=0 can_act=True$", "R-LAU-06: first run the next round, cooldown 0")
    c.text(r"^LQ r=11 B builder\(12,3\) step off EAST -> ok None; pos=\(10,6\) cheb_to_L=2[^\n]*\nLQ r=11 A launcher first run",
           "R-LAU-06: in r11 the older bot moves before the launcher's first turn")
    c.has(r"^LQ r=11 A launcher sees B bot on \(10,6\) cheb=2 can_launch->\(6, 6\)=False$", "R-LAU-06: after the step-off the launcher cannot pick it up")
    c.hasnot(r"^LQ r=\d+ A launcher launch", "no throw in the game")
    c.ok(not [e for e in c.g.events() if e[1] == "damage"], "no damage event in the game")
    c.res(b_units=1)


def c_sd_scale(c):
    """P47 (R-SCALE-06; docs/selection-argument-12.md 16.3): a Builder Bot's self_destruct() removes its +20 from our cost
    scale at once (140 -> 120 at the next core reading, builder cost 42 -> 36). Expected values: the review's run on fcode
    2.6.0 (experiments/2026-11-27-c1p-review/sd_scale_probe_log.txt)."""
    c.hasnot(r"^SD .*uncaught", "no uncaught exception in the probe bot")
    c.has(r"^SD r=0 A core spawned at \(4,3\) scale now 120\.0$", "first builder: +20")
    c.has(r"^SD r=2 A core scale=140\.0 builder_cost=42 units=3 ", "two builders: 140, builder cost 42")
    c.has(r"^SD r=3 A builder \(4,3\) self_destruct; scale before 140\.0$", "the builder self-destructs at 140")
    c.has(r"^SD r=4 A core scale=120\.0 builder_cost=36 units=2 ", "R-SCALE-06: the next core reading is 120, builder cost 36")
    c.hasnot(r"^SD r=(?:[4-9]|1[0-2]) A core scale=(?!120\.0)", "the scale stays 120 to the end")
    c.has(r"^SD r=12 B core scale=100\.0 ", "the other team's scale is untouched")


def load_probes():
    """rules/probes/probes.json: one object per probe game (id, bots a/b, map, seed, env, check function, register ids)."""
    with open(os.path.join(HERE, "probes", "probes.json")) as f:
        rows = json.load(f)
    out = []
    for r in rows:
        chk = c_val(r["expect_reject"]) if r["check"] == "c_val" else globals()[r["check"]]
        out.append((r["id"], r["a"], r["b"], r["map"], r["seed"], r.get("env", {}), chk, " ".join(r["covers"])))
    return out


PROBES = load_probes()
PROBE_IDS = {p[0] for p in PROBES}


def _bot(name):
    """A probe bot: a folder under rules/probes/bots/, or a repo path under bots/_probe/ (one .py file)."""
    return os.path.join(ROOT, name) if name.startswith("bots/_probe/") else os.path.join(BOTS, name)


def run_one(p, tmp):
    pid, a, b, m, seed, env, check, ids = p
    rp = os.path.join(tmp, pid + ".replay26")
    cmd = [FCODE, "run", _bot(a), _bot(b), os.path.join(MAPS, m + ".map26"),
           "--seed", str(seed), "--tle", "10", "--json", "--mark", "0", "--replay", rp]
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **env)
    pr = subprocess.run(cmd, cwd=tmp, env=e, capture_output=True, text=True, timeout=600)
    g = Game(pr.returncode, pr.stdout, pr.stderr, rp)
    c = Checks(g)
    if not getattr(check, "expect_reject", False) and (g.rc != 0 or g.res is None):
        c.ok(False, "fcode run failed: EXIT %d %s" % (g.rc, (pr.stderr or pr.stdout).strip()[-300:]))
    else:
        try:
            check(c)
        except Exception as ex:  # a check that crashes is a FAIL, not a pass
            c.ok(False, "check raised %s: %s" % (type(ex).__name__, ex))
    shown = " ".join("%s=%s" % kv for kv in env.items())
    return pid, " ".join(([shown] if shown else []) + ["fcode run", a, b, m + ".map26", "--seed", str(seed), "--tle 10 --json --mark 0"]), ids, c


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("only", nargs="*", help="probe ids to run (default: all)")
    ap.add_argument("-j", type=int, default=4, help="games at a time (default 4)")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    sel = [p for p in PROBES if not a.only or p[0] in a.only]
    unknown = [x for x in a.only if x not in PROBE_IDS]
    if unknown:
        sys.exit("unknown probe ids: %s" % unknown)
    if a.list:
        for p in sel:
            print("%s  %s vs %s on %s seed %d  [%s]" % (p[0], p[1], p[2], p[3], p[4], p[7]))
        return 0
    print("fcode: %s" % subprocess.run([FCODE, "--version"], capture_output=True, text=True).stdout.strip())
    tmp = tempfile.mkdtemp(prefix="rules-probes-")
    try:
        with ThreadPoolExecutor(max_workers=max(1, a.j)) as ex:
            results = list(ex.map(lambda p: run_one(p, tmp), sel))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    nfail = 0
    for pid, cmd, ids, c in results:
        if c.fails:
            nfail += 1
            print("FAIL %s [%s]  (%d of %d expectations failed)  $ %s" % (pid, ids, len(c.fails), c.n, cmd))
            for f in c.fails:
                print("     - %s" % f)
        else:
            print("PASS %s [%s]  (%d expectations)" % (pid, ids, c.n))
    print("games: %d  pass: %d  fail: %d" % (len(results), len(results) - nfail, nfail))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
