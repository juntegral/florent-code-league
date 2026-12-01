"""TFP: a puppet of TF's seat-A play on fano / tjorn / lofoten (test opponent only, never an upload).

TF beat us 12/12 as seat A on these maps with the same game each time (docs/build-v70-tf-seatb-2026-11-30.md). mkscript.py
turns one decoded server game into a per-builder script (tfp_script.json); this file plays it back:
- Core: spawns each scripted builder at its round and tile (later when the Ti is short), converts all Voltium to ammo
  every turn. After the server game's last round the base bot's core (real_main, V65) takes over.
- A builder takes the script whose spawn tile is its first tile and whose spawn round is the latest <= its first round
  (within 15 rounds; else it is the base bot's builder).
  It runs its steps in order, none before its round (moves, throws, builds with the scripted facing, heals, attacks,
  destroys); one move or one action per round. A move whose tile is blocked walks around it (BFS, map walls known);
  a build whose tile is taken: a sentinel takes the nearest free tile whose facing line reaches our core (r^2 32, TF's
  adapting shape: every TF sentinel on these maps faced our core), other builds are skipped after 4 rounds.
  While it waits for a step's round it heals a damaged friendly entity beside it.
- After its script: a builder that built a sentinel keeps doing so (whenever the Ti pays one, the nearest free tile whose
  line reaches our core; it heals its sentinel meanwhile); any other builder becomes the base bot's builder.
- Sentinels fire at an enemy builder on their line first, then at the core, then at any enemy (TF's shots: core and the
  builders on the line); spikes strike whenever an enemy is beside them; gunners fire their target; launchers do the
  scripted throws.
Marks (stdout): `tfp <event> r<round> ...`."""
import json
import os

from fcode import Direction, EntityType, Position

import real_main

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tfp_cfg.json")))
SC = CFG["script"]
E = tuple(SC["E"])
ECORE = {(E[0] + i, E[1] + j) for i in (0, 1) for j in (0, 1)}
WALLS = {tuple(t) for t in CFG.get("walls", [])}
BOTS = SC["bots"]
LAST_SPAWN = max(b["born"][0] for b in BOTS)
DIRS8 = [Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
         Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST]
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
KIND = {"conveyor": EntityType.CONVEYOR, "splitter": EntityType.SPLITTER, "harvester": EntityType.HARVESTER,
        "barrier": EntityType.BARRIER, "gunner": EntityType.GUNNER, "sentinel": EntityType.SENTINEL,
        "launcher": EntityType.LAUNCHER, "spike": EntityType.SPIKE, "mine": EntityType.MINE}
DIRECTED = ("conveyor", "splitter", "gunner", "sentinel")


def ray_hits(t, d, W, H):
    dx, dy = d.delta()
    k = 1
    while True:
        x, y = t[0] + k * dx, t[1] + k * dy
        if (k * dx) ** 2 + (k * dy) ** 2 > 32 or not (0 <= x < W and 0 <= y < H):
            return False
        if (x, y) in ECORE:
            return True
        k += 1


def facing_for(t, W, H):
    for d in DIRS8:
        if ray_hits(t, d, W, H):
            return d
    return None


class Player:
    def __init__(self):
        self.real = None
        self.mode = None
        self.i = None
        self.k = 0
        self.wait = 0
        self.env = {}
        self.tourer = False
        self.goal = None
        self.spawned = set()
        self.thrown = set()

    def say(self, s):
        print("tfp " + s)

    def base(self, ct):
        if self.real is None:
            self.real = real_main.Player()
        self.real.run(ct)

    # ---------------------------------------------------------------- dispatch
    def run(self, ct):
        r = ct.get_current_round()
        et = ct.get_entity_type()
        if self.mode is None:
            self.mode = "free"
            if et == EntityType.CORE:
                self.mode = "core"
            elif et == EntityType.BUILDER_BOT:
                p = ct.get_position()
                c = [j for j, b in enumerate(BOTS) if (b["born"][1], b["born"][2]) == (p.x, p.y) and b["born"][0] <= r <= b["born"][0] + 15]
                if c:
                    self.i = max(c, key=lambda j: BOTS[j]["born"][0])
                    self.mode = "script"
                    self.say("bot r%d i=%d at=%d,%d" % (r, self.i, p.x, p.y))
                else:
                    self.mode = "real"
            else:
                self.mode = "turret"
        try:
            if self.mode == "core":
                self.core(ct, r)
            elif self.mode == "script":
                self.script(ct, r)
            elif self.mode == "tour":
                self.tour(ct, r)
            elif self.mode == "turret":
                self.turret(ct, r, et)
            else:
                self.base(ct)
        except Exception as e:  # a test opponent: never stop on its own error
            self.say("err r%d %s %s" % (r, self.mode, str(e)[:80]))

    # ---------------------------------------------------------------- core
    def core(self, ct, r):
        if r > max(LAST_SPAWN + 1, SC.get("rounds", 0)):
            self.base(ct)
        else:
            for j, b in enumerate(BOTS):
                if j in self.spawned or b["born"][0] > r:
                    continue
                t = Position(b["born"][1], b["born"][2])
                if ct.can_spawn(t):
                    ct.spawn_builder(t)
                    self.spawned.add(j)
                    if r != b["born"][0]:
                        self.say("spawn r%d i=%d late %d" % (r, j, r - b["born"][0]))
                break
        v = ct.get_global_voltium()
        if v > 0 and ct.can_convert_ammo(v):
            ct.convert_ammo(v)

    # ---------------------------------------------------------------- turrets
    def turret(self, ct, r, et):
        me = ct.get_team()

        def enemy_at(t):
            b = ct.get_tile_builder_bot_id(t)
            if b is not None and ct.get_team(b) != me:
                return "bot"
            b = ct.get_tile_building_id(t)
            if b is not None and ct.get_team(b) != me:
                return "core" if (t.x, t.y) in ECORE else "bld"
            return None
        if et == EntityType.LAUNCHER:
            p = ct.get_position()
            for j, th in enumerate(SC.get("throws", [])):
                if j in self.thrown or (th[1], th[2]) != (p.x, p.y) or not th[0] - 3 <= r <= th[0] + 10:
                    continue
                f, t = Position(th[3], th[4]), Position(th[5], th[6])
                if ct.can_launch(f, t):
                    ct.launch(f, t)
                    self.thrown.add(j)
                    self.say("throw r%d to=%d,%d" % (r, t.x, t.y))
            return
        if et == EntityType.SPIKE:
            for t in ct.get_attackable_tiles():
                if enemy_at(t) and ct.can_fire(t):
                    ct.fire(t)
                    return
            return
        if et == EntityType.GUNNER:
            t = ct.get_gunner_target()
            if t is not None and enemy_at(t) and ct.can_fire(t):
                ct.fire(t)
            return
        if et == EntityType.SENTINEL:
            best = None
            for t in ct.get_attackable_tiles():
                k = enemy_at(t) if ct.is_in_vision(t) else None
                if k is None or not ct.can_fire(t):
                    continue
                rank = {"bot": 0, "core": 1, "bld": 2}[k]
                if best is None or rank < best[0]:
                    best = (rank, t)
            if best is not None:
                ct.fire(best[1])

    # ---------------------------------------------------------------- moving
    def passable(self, ct, x, y):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= x < W and 0 <= y < H) or (x, y) in WALLS or (x, y) in ECORE:
            return False
        p = Position(x, y)
        if ct.is_in_vision(p):
            if (x, y) != (ct.get_position().x, ct.get_position().y) and ct.get_tile_builder_bot_id(p) is not None:
                return False
            env = ct.get_tile_env(p)
            self.env[(x, y)] = env.name
            if env.name in ("WALL", "VOID"):
                return False
            bid = ct.get_tile_building_id(p)
            if bid is not None:
                return ct.get_entity_type(bid) in (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.MINE)
            return True
        return self.env.get((x, y)) not in ("WALL", "VOID")

    def free_tile(self, ct, t):
        if t in WALLS or t in ECORE:
            return False
        p = Position(t[0], t[1])
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= t[0] < W and 0 <= t[1] < H):
            return False
        if not ct.is_in_vision(p):
            return self.env.get(t) not in ("WALL", "VOID")
        return ct.get_tile_env(p).name not in ("WALL", "VOID") and ct.get_tile_building_id(p) is None and \
            ct.get_tile_builder_bot_id(p) is None

    def bfs(self, ct, goals, limit=3000):
        """First step toward the nearest goal tile: 'there' / Direction / None."""
        pos = ct.get_position()
        start = (pos.x, pos.y)
        if start in goals:
            return "there", 0
        prev = {start: None}
        q = [start]
        i = 0
        while i < len(q) and i < limit:
            c = q[i]
            i += 1
            if c in goals:
                n = c
                dist = 0
                while prev[n] != start:
                    n = prev[n]
                    dist += 1
                return pos.cardinal_direction_to(Position(n[0], n[1])), dist + 1
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n not in prev and self.passable(ct, n[0], n[1]):
                    prev[n] = c
                    q.append(n)
        return None, None

    def step_to(self, ct, goals):
        d, _ = self.bfs(ct, goals)
        if d == "there":
            return "there"
        if d is not None and ct.can_move(d):
            ct.move(d)
            return "moved"
        return "blocked"

    def heal_any(self, ct):
        if ct.get_action_cooldown() > 0:
            return False
        pos = ct.get_position()
        best = None
        for a, b in N4:
            t = Position(pos.x + a, pos.y + b)
            bid = ct.get_tile_building_id(t) if ct.is_in_vision(t) else None
            if bid is None or ct.get_team(bid) != ct.get_team():
                continue
            if ct.get_hp(bid) < ct.get_max_hp(bid) and ct.can_heal(t) and ct.get_global_resources() >= 2:
                k = ct.get_entity_type(bid)
                rank = 0 if k == EntityType.SENTINEL else 1 if k == EntityType.CORE else 2
                if best is None or rank < best[0]:
                    best = (rank, t)
        if best is not None:
            ct.heal(best[1])
            return True
        return False

    # ---------------------------------------------------------------- the script
    def sentinel_alt(self, ct, near):
        """Nearest free tile (to `near`) whose facing line reaches our core, with a passable side tile."""
        W, H = ct.get_map_width(), ct.get_map_height()
        best = None
        for x in range(max(0, E[0] - 6), min(W, E[0] + 8)):
            for y in range(max(0, E[1] - 6), min(H, E[1] + 8)):
                t = (x, y)
                d = facing_for(t, W, H)
                if d is None or not self.free_tile(ct, t):
                    continue
                if not any(self.passable(ct, x + a, y + b) for a, b in N4):
                    continue
                dd = (x - near[0]) ** 2 + (y - near[1]) ** 2
                if best is None or dd < best[0]:
                    best = (dd, t, d)
        return best

    def do_build(self, ct, kind, t, d):
        """'built' / 'wait' (walking or saving) / 'bad' (cannot be built there)."""
        pos = ct.get_position()
        T = Position(t[0], t[1])
        if abs(pos.x - t[0]) + abs(pos.y - t[1]) != 1:
            stands = {(t[0] + a, t[1] + b) for a, b in N4 if self.passable(ct, t[0] + a, t[1] + b)}
            if not stands:
                return "bad"
            res = self.step_to(ct, stands)
            return "bad" if res == "blocked" and self.wait > 6 else "wait"
        et = KIND[kind]
        extra = d if kind in DIRECTED else None
        if ct.can_build(et, T, extra):
            ct.build(et, T, extra)
            if kind == "sentinel":
                self.tourer = True
                self.say("sentinel r%d at=%d,%d d=%s" % (ct.get_current_round(), t[0], t[1], d.name))
            return "built"
        cost = {"sentinel": ct.get_sentinel_cost, "harvester": ct.get_harvester_cost, "conveyor": ct.get_conveyor_cost,
                "spike": ct.get_spike_cost, "launcher": ct.get_launcher_cost, "gunner": ct.get_gunner_cost,
                "barrier": ct.get_barrier_cost, "mine": ct.get_mine_cost, "splitter": ct.get_splitter_cost}[kind]()
        if ct.get_global_resources() < cost or ct.get_action_cooldown() > 0:
            return "wait"
        return "bad"

    def script(self, ct, r):
        steps = BOTS[self.i]["steps"]
        while self.k < len(steps):
            s = steps[self.k]
            if s[0] > r:
                self.heal_any(ct)
                return
            op = s[1]
            pos = ct.get_position()
            if op == "move":
                if (pos.x, pos.y) == (s[2], s[3]):
                    self.k += 1
                    self.wait = 0
                    continue
                if not self.passable(ct, s[2], s[3]) and abs(pos.x - s[2]) + abs(pos.y - s[3]) <= 1:
                    self.wait += 1
                    if self.wait > 3:
                        self.k += 1
                        self.wait = 0
                    return
                res = self.step_to(ct, {(s[2], s[3])})
                if res == "blocked":
                    self.wait += 1
                    if self.wait > 3:
                        self.k += 1
                        self.wait = 0
                return
            if op == "throw":
                if (pos.x, pos.y) == (s[2], s[3]) or self.wait > 10:
                    self.k += 1
                    self.wait = 0
                    continue
                self.wait += 1
                return
            if op in ("heal", "attack", "destroy"):
                t = Position(s[2], s[3])
                self.k += 1
                if abs(pos.x - s[2]) + abs(pos.y - s[3]) != 1 or not ct.is_in_vision(t):
                    continue
                if op == "heal" and ct.can_heal(t):
                    bid = ct.get_tile_building_id(t)
                    if bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid):
                        ct.heal(t)
                        return
                elif op == "attack" and ct.can_fire(t):
                    ct.fire(t)
                    return
                elif op == "destroy" and ct.can_destroy(t):
                    ct.destroy(t)
                continue
            if op == "build":
                kind = s[2]
                t = tuple(s[3:5]) if self.goal is None else self.goal[0]
                d = (getattr(Direction, s[5].upper()) if s[5] else None) if self.goal is None else self.goal[1]
                res = self.do_build(ct, kind, t, d)
                if res == "built":
                    self.k += 1
                    self.wait = 0
                    self.goal = None
                    return
                if res == "bad":
                    self.wait += 1
                    if kind == "sentinel" and self.wait <= 30:
                        alt = self.sentinel_alt(ct, tuple(s[3:5]))
                        if alt is not None and alt[1] != t:
                            self.goal = (alt[1], alt[2])
                            self.say("alt r%d %d,%d -> %d,%d" % (r, s[3], s[4], alt[1][0], alt[1][1]))
                        return
                    if self.wait > 4:
                        self.say("skip r%d %s %d,%d" % (r, kind, s[3], s[4]))
                        self.k += 1
                        self.wait = 0
                        self.goal = None
                    return
                self.wait += 1 if ct.get_action_cooldown() == 0 else 0
                return
            self.k += 1
        self.mode = "tour" if self.tourer else "real"
        self.say("end r%d i=%d -> %s" % (r, self.i, self.mode))
        if self.mode == "tour":
            self.tour(ct, r)
        else:
            self.base(ct)

    # ---------------------------------------------------------------- after the script: the sentinel tour
    def tour(self, ct, r):
        if self.goal is not None:
            t, d = self.goal
            if not self.free_tile(ct, t):
                self.goal = None
            else:
                res = self.do_build(ct, "sentinel", t, d)
                if res in ("built", "bad"):
                    self.goal = None
                return
        if ct.get_global_resources() >= ct.get_sentinel_cost():
            p = ct.get_position()
            alt = self.sentinel_alt(ct, (p.x, p.y))
            if alt is not None:
                self.goal = (alt[1], alt[2])
                self.say("tour r%d to=%d,%d" % (r, alt[1][0], alt[1][1]))
                return
        self.heal_any(ct)
