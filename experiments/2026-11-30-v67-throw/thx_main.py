"""THX: a local test opponent that copies the top teams' launcher war on the width-2 pit maps (andoya, sognefjord;
docs/build-v67-throwmaps-2026-11-30.md). Built by mkthx.py into an upload-shaped folder: the base bot's files, its entry
renamed real_main.py, this file as main.py and thx_cfg.json. Test opponent only, never an upload.

What it copies (decoded server games, experiments/2026-11-30-v67-throw/README.md):
- Clankers / Merch / Fable / TF / Pantheon keep one launcher L on their side next to the pit and throw builder after
  builder across it onto a tile T of the enemy side (Clankers: always the same tile; the others: several tiles near the
  enemy core); the first throw comes at r4-7 (TF, Pantheon, Fable, Merch) or r16 (Clankers).
- The thrown builder builds spikes beside the enemy's conveyors and harvesters (their lines die: 30-40 of our conveyors
  lost by r200 against Clankers), and walks toward the enemy core when it sees none.

How:
- The wrapper core spawns one raider at each scheduled round (sched = first, first + period, ...; cap raiders) before the
  base core's turn; a builder whose first turn is one round after a scheduled round is a raider (each unit has its own
  Player, so the round is the only shared signal). Everything else is the base bot (its economy and defence).
- A raider walks to Q (orthogonal neighbour of L), builds the launcher on L when there is none, and waits on Q.
- The launcher on L throws the builder standing on Q onto T: mode "fixed" tries T[0] first, mode "rot" goes round the
  list (the next throw takes the next tile), each falling back to the other tiles when the throw is not legal.
- A landed raider (the pit between it and its first tile) picks the free tile that touches the most enemy conveyors /
  splitters / harvesters it sees (not touching the enemy core), walks beside it and builds a spike; with none in sight it
  walks toward the enemy core. Marks (stdout): `thx <event> r<round> ...`."""
import json
import os

from fcode import EntityType, Position

import real_main

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "thx_cfg.json")))
L = tuple(CFG["L"])
Q = tuple(CFG["Q"])
TS = [tuple(t) for t in CFG["T"]]
E = tuple(CFG["E"])
WALLS = {tuple(t) for t in CFG.get("walls", [])}
ECORE = {(E[0] + i, E[1] + j) for i in (0, 1) for j in (0, 1)}
SCHED = set(range(CFG["first"], CFG["first"] + CFG["period"] * CFG["cap"], CFG["period"]))
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
LINE = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.HARVESTER)


def cheb_core(x, y):
    dx = max(E[0] - x, 0, x - (E[0] + 1))
    dy = max(E[1] - y, 0, y - (E[1] + 1))
    return max(dx, dy)


class Player:
    def __init__(self):
        self.real = None
        self.mode = None
        self.home = None
        self.k = 0
        self.env = {}

    def say(self, s):
        print("thx " + s)

    def run(self, ct):
        r = ct.get_current_round()
        if self.mode is None:
            et = ct.get_entity_type()
            p = ct.get_position()
            self.mode = "real"
            if et == EntityType.BUILDER_BOT and (r - 1) in SCHED:
                self.mode = "raid"
                self.home = p
                self.say("pick r%d id%d at=%d,%d" % (r, ct.get_id(), p.x, p.y))
            elif et == EntityType.LAUNCHER and (p.x, p.y) == L:
                self.mode = "lau"
            elif et == EntityType.CORE:
                self.mode = "core"
        try:
            if self.mode == "raid":
                return self.raid(ct, r)
            if self.mode == "lau":
                return self.lau(ct, r)
            if self.mode == "core" and r in SCHED:
                self.spawn(ct, r)
        except Exception as e:      # a test opponent: never stop on its own error
            self.say("err r%d %s %s" % (r, self.mode, str(e)[:60]))
            if self.mode in ("raid", "lau"):
                return
        if self.real is None:
            self.real = real_main.Player()
        self.real.run(ct)

    # ---------------------------------------------------------------- core: the raider spawn
    def spawn(self, ct, r):
        if ct.get_global_resources() < ct.get_builder_bot_cost() + CFG.get("spawn_reserve", 0):
            return
        c = ct.get_position()
        best = None
        for dx in (-1, 0, 1, 2):
            for dy in (-1, 0, 1, 2):
                q = Position(c.x + dx, c.y + dy)
                if ct.can_spawn(q):
                    d = (q.x - Q[0]) ** 2 + (q.y - Q[1]) ** 2
                    if best is None or d < best[0]:
                        best = (d, q)
        if best is not None:
            ct.spawn_builder(best[1])
            self.say("spawn r%d at=%d,%d" % (r, best[1].x, best[1].y))

    # ---------------------------------------------------------------- the launcher on L
    def lau(self, ct, r):
        qp = Position(Q[0], Q[1])
        if not ct.can_act() or not ct.is_in_vision(qp):
            return
        uid = ct.get_tile_builder_bot_id(qp)
        if uid is None or ct.get_team(uid) != ct.get_team():
            return
        n = len(TS)
        order = list(range(n))
        if CFG.get("mode") == "rot":
            order = [(self.k + i) % n for i in range(n)]
        for i in order:
            t = Position(TS[i][0], TS[i][1])
            if ct.can_launch(qp, t):
                ct.launch(qp, t)
                self.k = i + 1
                self.say("throw r%d to=%d,%d" % (r, t.x, t.y))
                return

    # ---------------------------------------------------------------- walking
    def passable(self, ct, x, y, me):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= x < W and 0 <= y < H) or (x, y) in WALLS or (x, y) in ECORE:
            return False
        p = Position(x, y)
        if ct.is_in_vision(p):
            if ct.get_tile_builder_bot_id(p) is not None and (x, y) != me:
                return False
            env = ct.get_tile_env(p)
            if env.name in ("WALL", "VOID"):
                return False
            bid = ct.get_tile_building_id(p)
            if bid is not None:
                k = ct.get_entity_type(bid)
                return k in (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.MINE)
            return True
        return True

    def step_to(self, ct, goals):
        pos = ct.get_position()
        start = (pos.x, pos.y)
        if start in goals:
            return "there"
        if ct.get_move_cooldown() > 0:
            return "wait"
        prev = {start: None}
        q = [start]
        i = 0
        found = None
        while i < len(q) and i < 1500:
            c = q[i]
            i += 1
            if c in goals:
                found = c
                break
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n in prev or not self.passable(ct, n[0], n[1], start):
                    continue
                prev[n] = c
                q.append(n)
        if found is None:
            return "nopath"
        n = found
        while prev[n] != start:
            n = prev[n]
        d = pos.direction_to(Position(n[0], n[1]))
        if ct.can_move(d):
            ct.move(d)
            return "moved"
        return "blocked"

    # ---------------------------------------------------------------- the raider
    def raid(self, ct, r):
        pos = ct.get_position()
        if not ct.pit_separates(pos, self.home):
            lp = Position(L[0], L[1])
            if ct.is_in_vision(lp):
                bid = ct.get_tile_building_id(lp)
                if bid is None:
                    res = self.step_to(ct, {Q})
                    if res == "there" and ct.can_act() and ct.get_global_resources() >= ct.get_launcher_cost() and \
                            ct.can_build_launcher(lp):
                        ct.build_launcher(lp)
                        self.say("launcher r%d at=%d,%d" % (r, lp.x, lp.y))
                    return
            self.step_to(ct, {Q})
            return
        # landed
        me = ct.get_team()
        lines = set()
        for bid in ct.get_nearby_buildings():
            if ct.get_team(bid) != me and ct.get_entity_type(bid) in LINE:
                q = ct.get_position(bid)
                lines.add((q.x, q.y))
        best = None
        for a in lines:
            for dx, dy in N8:
                s = (a[0] + dx, a[1] + dy)
                sp = Position(s[0], s[1])
                if s in WALLS or cheb_core(*s) <= 1 or not ct.is_in_vision(sp):
                    continue
                if ct.get_tile_env(sp).name != "EMPTY" or ct.get_tile_building_id(sp) is not None:
                    continue
                if ct.get_tile_builder_bot_id(sp) is not None and s != (pos.x, pos.y):
                    continue
                sc = sum(1 for ex, ey in N8 if (s[0] + ex, s[1] + ey) in lines)
                d = abs(s[0] - pos.x) + abs(s[1] - pos.y)
                key = (-sc, d, s)
                if best is None or key < best[0]:
                    best = (key, s)
        if best is not None:
            s = best[1]
            sp = Position(s[0], s[1])
            stands = {(s[0] + a, s[1] + b) for a, b in N4 if self.passable(ct, s[0] + a, s[1] + b, (pos.x, pos.y))}
            if (pos.x, pos.y) in stands:
                if ct.can_act() and ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(sp):
                    ct.build_spike(sp)
                    self.say("spike r%d at=%d,%d" % (r, s[0], s[1]))
                return
            self.step_to(ct, stands)
            return
        W, H = ct.get_map_width(), ct.get_map_height()
        goals = {(E[0] + a, E[1] + b) for a in range(-3, 5) for b in range(-3, 5) if cheb_core(E[0] + a, E[1] + b) == 3
                 and 0 <= E[0] + a < W and 0 <= E[1] + b < H}
        self.step_to(ct, goals)
