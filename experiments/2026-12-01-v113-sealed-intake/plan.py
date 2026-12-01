"""Order surgery for race orders (race_sched format): move build ops between builders, add a builder, plan walks.

A seat order is {"spawns": [(round, x, y)], "deaths": [round|None], "ops": {k: [op]}} with ops ("m", r, x, y) step,
("b", r, kind, x, y, dir) build, ("d", r, x, y) destroy, ("p"/"q", ...) pulses. The executor (bots/v15/race_sched.py
RaceBuilder.turn) plays an op at its round or later, one step or one build per round (destroys also after a step), and
skips an op that cannot be made for STUCK rounds. Passable (docs/florent-docs.md:960-982): empty, ore without a building,
conveyor, splitter; not walls, void, harvesters, barriers, turrets, the core footprint, another builder."""
import copy
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
from enddump_data import BOARD  # noqa: E402

BLOCKING = ("harvester", "barrier", "gunner", "sentinel", "launcher", "spike")
D4 = ((0, -1), (1, 0), (0, 1), (-1, 0))


def builds(seat):
    """(round, k, kind, x, y, dir) of every build op."""
    out = []
    for k, ops in seat["ops"].items():
        for o in ops:
            if o[0] == "b":
                out.append((o[1], k, o[2], o[3], o[4], o[5]))
    return sorted(out)


def pos_at(seat, k, r):
    """Builder k's tile before its ops of round r (the last step before r; its spawn tile before any)."""
    p = tuple(seat["spawns"][k][1:])
    for a in seat["ops"].get(k, []):
        if a[0] == "m" and a[1] < r:
            p = (a[2], a[3])
    return p


class Board:
    def __init__(self, m, seat, core):
        self.w, self.h, self.t = BOARD[m]
        self.core = {(core[0] + i, core[1] + j) for i in (0, 1) for j in (0, 1)}
        self.blk = {}   # tile -> round a blocking building is built there (by the seat's own order)
        for r, k, kind, x, y, d in builds(seat):
            if kind in BLOCKING:
                self.blk[(x, y)] = min(r, self.blk.get((x, y), 10 ** 6))

    def passable(self, p, r):
        x, y = p
        if not (0 <= x < self.w and 0 <= y < self.h):
            return False
        if self.t[y * self.w + x] in "15":
            return False
        if p in self.core:
            return False
        b = self.blk.get(p)
        return b is None or b > r

    def path(self, a, goals, r):
        """Shortest step list from a to the nearest tile in goals (passable at round r), or None."""
        if a in goals:
            return []
        prev = {a: None}
        q = [a]
        i = 0
        while i < len(q):
            c = q[i]
            i += 1
            for dx, dy in D4:
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not self.passable(n, r + 40):
                    continue
                prev[n] = c
                if n in goals:
                    out = [n]
                    while prev[out[-1]] != a:
                        out.append(prev[out[-1]])
                    return out[::-1]
                q.append(n)
        return None


def plan(board, start, t0, targets, avoid=()):
    """Ops that walk from `start` and build each target (kind, x, y, dir) in turn, the first op at round t0; a stand is
    an orthogonal neighbour of the target (not the target), not in `avoid`. Returns (ops, next round, end tile)."""
    ops, p, t = [], start, t0
    for kind, x, y, d in targets:
        stands = {(x + dx, y + dy) for dx, dy in D4}
        stands = {s for s in stands if board.passable(s, t) and s not in avoid}
        st = board.path(p, stands, t)
        if st is None:
            raise ValueError("no stand for %s %s from %s" % (kind, (x, y), p))
        for s in st:
            ops.append(("m", t, s[0], s[1]))
            t += 1
            p = s
        ops.append(("b", t, kind, x, y, d))
        t += 1
    return ops, t, p


def take(seat, tiles):
    """Remove the build ops of `tiles` from every builder; return {(x, y): (kind, dir)} of what was removed."""
    got = {}
    for k in seat["ops"]:
        keep = []
        for o in seat["ops"][k]:
            if o[0] == "b" and (o[3], o[4]) in tiles:
                got[(o[3], o[4])] = (o[2], o[5])
            else:
                keep.append(o)
        seat["ops"][k] = keep
    pool = seat.get("pool", {})
    for t in tiles:
        if t in pool:
            v = pool.pop(t)
            got.setdefault(t, v)
    return got


def drop_to_pool(s, k, r_from, r_to=None):
    """Builder k's build ops in [r_from, r_to) go to the seat's pool (another builder takes them with take())."""
    pool = s.setdefault("pool", {})
    for o in s["ops"][k]:
        if o[0] == "b" and o[1] >= r_from and (r_to is None or o[1] < r_to):
            pool[(o[3], o[4])] = (o[2], o[5])


def add_builder(seat, m, core, spawn, tiles, die=True, avoid=()):
    """A new builder spawned at spawn = (round, x, y) that builds `tiles` (taken from the other builders) in this order,
    then dies (die_now) after its last op."""
    s = copy.deepcopy(seat)
    s["spawns"], s["deaths"] = list(s["spawns"]), list(s["deaths"])
    s["ops"] = {k: list(v) for k, v in s["ops"].items()}
    board = Board(m, seat, core)
    s["pool"] = dict(seat.get("pool", {}))
    got = take(s, set(tiles))
    tg = [(got[t][0], t[0], t[1], got[t][1]) for t in tiles]
    ops, t, _ = plan(board, (spawn[1], spawn[2]), spawn[0] + 1, tg, avoid)
    k = len(s["spawns"])
    s["spawns"].append(tuple(spawn))
    s["deaths"].append(t if die else None)
    s["ops"][k] = ops
    return s, k


def add_builder_new(seat, m, core, spawn, targets, death=None):
    """A new builder spawned at spawn = (round, x, y) that builds NEW buildings `targets` [(kind, x, y, dir)] in this
    order (not taken from anyone); death None (it lives on) or "end" (dies after its last op)."""
    s = copy.deepcopy(seat)
    s["spawns"], s["deaths"] = list(s["spawns"]), list(s["deaths"])
    s["ops"] = {k: list(v) for k, v in s["ops"].items()}
    board = Board(m, seat, core)
    ops, t, _ = plan(board, (spawn[1], spawn[2]), spawn[0] + 1, targets)
    k = len(s["spawns"])
    s["spawns"].append(tuple(spawn))
    s["deaths"].append(t if death == "end" else None)
    s["ops"][k] = ops
    s["new_builds"] = s.get("new_builds", 0) + len(targets)
    return s, k


def passby(seat, k, t_from, belts, dist, margin=1, last=999):
    """Builder k destroys, in every round t >= t_from, each own belt beside it (before and after its step of that round)
    whose stacks can no longer reach the core: t - 1 + d > last + margin (d: chain distance in `dist`). Positions from
    its order (an op that runs late would put the destroy late too - still safe: the rule only gets looser). Returns
    (seat, destroyed tiles in order)."""
    s = copy.deepcopy(seat)
    s["ops"] = {kk: list(v) for kk, v in s["ops"].items()}
    have = {(o[2], o[3]) for ops in s["ops"].values() for o in ops if o[0] == "d"}
    built_late = {(o[3], o[4]) for ops in s["ops"].values() for o in ops if o[0] == "b" and o[1] >= t_from}
    gone = set(have)
    out = []
    pos = pos_at(s, k, t_from)
    ops = s["ops"][k]
    rounds = sorted({o[1] for o in ops if o[1] >= t_from} | set(range(t_from, last + 1)))
    new = [o for o in ops if o[1] < t_from]
    by_r = {}
    for o in ops:
        if o[1] >= t_from:
            by_r.setdefault(o[1], []).append(o)
    added = []

    def kill(p, t):
        res = []
        for dx, dy in D4:
            q = (p[0] + dx, p[1] + dy)
            if q in belts and q not in gone and q not in built_late and t - 1 + dist[q] > last + margin:
                gone.add(q)
                res.append(("d", t, q[0], q[1]))
                added.append((t, q))
        return res
    for t in rounds:
        grp = by_r.get(t, [])
        new += kill(pos, t)
        for o in grp:
            new.append(o)
            if o[0] == "m":
                pos = (o[2], o[3])
                new += kill(pos, t)
    s["ops"][k] = new
    return s, added


def replan(seat, m, core, k, r_from, tiles, death=None, back=None, avoid=()):
    """Builder k drops its ops from round r_from on, builds `tiles` (taken from every builder) from its tile at r_from,
    and then (back = round) walks to its tile before round `back` and plays its old ops from `back` on; or dies after
    its last op (death="end") / at its old death."""
    s = copy.deepcopy(seat)
    s["deaths"] = list(s["deaths"])
    s["ops"] = {kk: list(v) for kk, v in s["ops"].items()}
    board = Board(m, seat, core)
    start = pos_at(seat, k, r_from)
    old = list(seat["ops"][k])
    s["pool"] = dict(seat.get("pool", {}))
    drop_to_pool(s, k, r_from, back)
    got = take(s, set(tiles))
    tg = [(got[t][0], t[0], t[1], got[t][1]) for t in tiles]
    ops, t, p = plan(board, start, r_from, tg, avoid)
    head = [o for o in s["ops"][k] if o[1] < r_from]
    tail = []
    if back is not None:
        goal = pos_at(seat, k, back)
        st = board.path(p, {goal}, t) or []
        for q in st:
            ops.append(("m", t, q[0], q[1]))
            t += 1
        tail = [o for o in old if o[1] >= back and not (o[0] == "b" and (o[3], o[4]) in got)]
    s["ops"][k] = head + ops + tail
    if death == "end":
        s["deaths"][k] = t
    return s
