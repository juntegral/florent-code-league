"""TFX (v68 copy, experiments/2026-11-30-v68-ftl/): + SL, the sentinel tiles TF took one after another in our server losses
(fano / tjorn / lofoten, v46-v49 decoded by losses.py / timeline.py): when a sentinel dies (or its tile is taken) the builder
goes to the next SL tile before the nearest-reach fallback; facing = the first direction whose line reaches the enemy core.

TFX: a local test opponent that copies TF's early sentinel on the close-core maps (docs/build-v64-close-maps-2026-11-29.md).

Built by mkproxy.py into an upload-shaped folder: the base bot's files, its entry renamed real_main.py, this file as
main.py and tfx_cfg.json. Test opponent only, never an upload.

- One builder (the one whose first turn is round WHO) leaves the base bot: it walks to an orthogonal neighbour of the
  sentinel tile S that TF used on this map and seat (decoded TF wins, tfx_cfg.json) and builds a sentinel there facing D,
  as soon as the titanium pays it. When S cannot take it (a building or a wall), and FALLBACK is on, it takes the nearest
  tile to S whose facing line reaches a tile of the enemy core (r^2 32, the sentinel's reach) -- the adapting opponent.
  After the sentinel stands, the builder heals it (and attacks an enemy building beside it); when the sentinel dies it
  tries again, RETRIES times. A builder that dies is replaced by the next builder that reaches its first turn.
- The sentinel of this team whose line reaches the enemy core fires at the core first, then at any enemy on its line.
- HOLD: from round 3 until round HOLD (TF's sentinel round + 3), the base bot's core and builders skip their turn while
  the stock is below a sentinel's price + 10 (TF spends its opening on the sentinel; without it the base bot's economy
  took the Ti and the sentinel came r20-40 instead of TF's r9).
- The core converts all Voltium to ammo each turn after the base core's turn (TF fired from r16 on tjorn).
- Everything else is the base bot. Marks (stdout): `tfx <event> r<round> ...`."""
import json
import os

from fcode import Direction, EntityType, Position

import real_main

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tfx_cfg.json")))
S0 = tuple(CFG["S"])
E = tuple(CFG["E"])                       # enemy core top-left (2x2)
WALLS = {tuple(t) for t in CFG.get("walls", [])}
ECORE = {(E[0] + i, E[1] + j) for i in (0, 1) for j in (0, 1)}
DIRS8 = [Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
         Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST]
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _dxy(d):
    return d.delta()


def ray_hits(t, d, W, H):
    dx, dy = _dxy(d)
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


class _State:
    who = None


class Player:
    def __init__(self):
        self.real = real_main.Player()
        self.mode = None
        self.T = None
        self.D = None
        self.built = False
        self.tries = CFG.get("retries", 3)
        self.env = {}

    def say(self, s):
        print("tfx " + s)

    # ---------------------------------------------------------------- dispatch
    def run(self, ct):
        r = ct.get_current_round()
        if self.mode is None:
            et = ct.get_entity_type()
            self.mode = "real"
            if et == EntityType.BUILDER_BOT and r >= CFG.get("who", 1) and r <= CFG.get("who", 1) + CFG.get("window", 0):
                self.mode = "tf"
                self.T = S0
                self.D = getattr(Direction, CFG["D"])
                self.say("pick r%d id%d S=%s" % (r, ct.get_id(), S0))
            elif et == EntityType.SENTINEL:
                p = ct.get_position()
                if ray_hits((p.x, p.y), ct.get_direction(), ct.get_map_width(), ct.get_map_height()):
                    self.mode = "sen"
        if self.mode == "tf":
            try:
                self.tf(ct, r)
            except Exception as e:  # a test opponent: never stop on its own error
                self.say("err r%d %s" % (r, str(e)[:60]))
            return
        if self.mode == "sen":
            try:
                if self.sen(ct):
                    return
            except Exception as e:
                self.say("err r%d %s" % (r, str(e)[:60]))
        if 3 <= r < CFG.get("hold", 0) and ct.get_entity_type() in (EntityType.CORE, EntityType.BUILDER_BOT) and \
                ct.get_global_resources() < ct.get_sentinel_cost() + 10:
            return              # HOLD: the base bot waits while the stock is below a sentinel (TF's opening spends on it)
        self.real.run(ct)
        if ct.get_entity_type() == EntityType.CORE:
            v = ct.get_global_voltium()
            if v > 0 and ct.can_convert_ammo(v):
                ct.convert_ammo(v)

    # ---------------------------------------------------------------- sentinel
    def sen(self, ct):
        best = None
        for t in ct.get_attackable_tiles():
            if not ct.can_fire(t):
                continue
            bid = ct.get_tile_building_id(t)
            uid = ct.get_tile_builder_bot_id(t)
            me = ct.get_team()
            enemy = (bid is not None and ct.get_team(bid) != me) or (uid is not None and ct.get_team(uid) != me)
            if (t.x, t.y) in ECORE and enemy:
                best = t
                break
            if enemy and best is None:
                best = t
        if best is not None:
            ct.fire(best)
        return True

    # ---------------------------------------------------------------- the TF builder
    def passable(self, ct, x, y):
        W, H = ct.get_map_width(), ct.get_map_height()
        if not (0 <= x < W and 0 <= y < H):
            return False
        if (x, y) in WALLS:
            return False
        p = Position(x, y)
        if ct.is_in_vision(p):
            if ct.get_tile_builder_bot_id(p) is not None and (x, y) != (ct.get_position().x, ct.get_position().y):
                return False
            env = ct.get_tile_env(p)
            self.env[(x, y)] = env
            if env.name in ("WALL", "VOID"):
                return False
            if (x, y) in ECORE:
                return False
            bid = ct.get_tile_building_id(p)
            if bid is not None:
                k = ct.get_entity_type(bid)
                return k in (EntityType.CONVEYOR, EntityType.SPLITTER) or (k == EntityType.MINE)
            return True
        env = self.env.get((x, y))
        return env is None or env.name not in ("WALL", "VOID")

    def free_target(self, ct, t):
        if t in WALLS:
            return False
        p = Position(t[0], t[1])
        if not ct.is_in_vision(p):
            return self.env.get(t) is None or self.env[t].name not in ("WALL", "VOID")
        if ct.get_tile_env(p).name in ("WALL", "VOID") or t in ECORE:
            return False
        return ct.get_tile_building_id(p) is None

    def next_sl(self, ct):
        W, H = ct.get_map_width(), ct.get_map_height()
        sl = CFG.get("SL") or []
        while getattr(self, "sli", 0) < len(sl):
            t = tuple(sl[getattr(self, "sli", 0)])
            self.sli = getattr(self, "sli", 0) + 1
            d = facing_for(t, W, H)
            if d is not None and self.free_target(ct, t):
                self.T, self.D = t, d
                return True
        return False

    def fallback(self, ct):
        W, H = ct.get_map_width(), ct.get_map_height()
        cands = []
        for x in range(max(0, E[0] - 6), min(W, E[0] + 8)):
            for y in range(max(0, E[1] - 6), min(H, E[1] + 8)):
                t = (x, y)
                if t in ECORE or t == self.T:
                    continue
                d = facing_for(t, W, H)
                if d is None or not self.free_target(ct, t):
                    continue
                if not any(self.passable(ct, x + a, y + b) for a, b in N4):
                    continue
                cands.append(((x - S0[0]) ** 2 + (y - S0[1]) ** 2, t, d))
        if not cands:
            return False
        cands.sort()
        _, self.T, self.D = cands[0]
        return True

    def step_to(self, ct, goals):
        pos = ct.get_position()
        start = (pos.x, pos.y)
        if start in goals:
            return "there"
        prev = {start: None}
        q = [start]
        i = 0
        found = None
        while i < len(q) and i < 2500:
            c = q[i]
            i += 1
            if c in goals:
                found = c
                break
            for a, b in N4:
                n = (c[0] + a, c[1] + b)
                if n in prev or not self.passable(ct, n[0], n[1]):
                    continue
                prev[n] = c
                q.append(n)
        if found is None:
            return "nopath"
        n = found
        while prev[n] != start:
            n = prev[n]
        d = pos.cardinal_direction_to(Position(n[0], n[1]))
        if ct.can_move(d):
            ct.move(d)
            return "moved"
        return "blocked"

    def tf(self, ct, r):
        if r < CFG.get("from", 0):
            return
        T = Position(self.T[0], self.T[1])
        if self.built:
            sid = ct.get_tile_building_id(T) if ct.is_in_vision(T) else None
            if sid is not None and ct.get_team(sid) == ct.get_team() and ct.get_entity_type(sid) == EntityType.SENTINEL:
                pos = ct.get_position()
                if abs(pos.x - T.x) + abs(pos.y - T.y) == 1 and ct.can_act():
                    if ct.get_hp(sid) < ct.get_max_hp(sid) and ct.can_heal(T):
                        ct.heal(T)
                        return
                    for a, b in N4:
                        q = Position(pos.x + a, pos.y + b)
                        bid = ct.get_tile_building_id(q) if ct.is_in_vision(q) else None
                        if bid is not None and ct.get_team(bid) != ct.get_team() and ct.can_fire(q):
                            ct.fire(q)
                            return
                return
            self.built = False
            self.tries -= 1
            self.say("lost r%d at=%d,%d tries=%d" % (r, T.x, T.y, self.tries))
            if self.tries <= 0:
                self.mode = "idle"
                return
            if CFG.get("fallback", True):
                self.T, self.D = S0, getattr(Direction, CFG["D"])
            if self.next_sl(ct):
                self.say("next r%d to=%d,%d" % (r, self.T[0], self.T[1]))
        if not self.free_target(ct, self.T) and self.next_sl(ct):
            self.say("next r%d to=%d,%d" % (r, self.T[0], self.T[1]))
            T = Position(self.T[0], self.T[1])
        if not self.free_target(ct, self.T):
            if not CFG.get("fallback", True) or not self.fallback(ct):
                return
            self.say("fallback r%d to=%d,%d" % (r, self.T[0], self.T[1]))
            T = Position(self.T[0], self.T[1])
        stands = {(T.x + a, T.y + b) for a, b in N4 if self.passable(ct, T.x + a, T.y + b)}
        res = self.step_to(ct, stands)
        if r < 14 or res != "moved" and r % 10 == 0:
            self.say("step r%d %s at=%d,%d T=%s n=%d" % (r, res, ct.get_position().x, ct.get_position().y, self.T, len(stands)))
        if res == "there":
            if ct.get_global_resources() >= ct.get_sentinel_cost() and ct.can_build_sentinel(T, self.D):
                ct.build_sentinel(T, self.D)
                self.built = True
                self.say("sentinel r%d at=%d,%d d=%s" % (r, T.x, T.y, self.D.name))
        elif res == "nopath" and CFG.get("fallback", True):
            self.fallback(ct)
