"""Replay state tracker for the arg8 counterfactual measurements (read-only on replays; replays live in scratch).
track(path, seat) -> Game with per-round snapshots (state after turn r), per-round events and per-unit actions.
Kinds are decode.py's names. Entity tuple: (kind, x, y, hp, team, dir). team 'A'/'B'. Standard library + tools/replay."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode, branch  # noqa: E402

KINDS = decode.ENTITY_KINDS.values()
VEC = {1: (0, -1), 2: (1, -1), 3: (1, 0), 4: (1, 1), 5: (0, 1), 6: (-1, 1), 7: (-1, 0), 8: (-1, -1)}
BLOCK = ("harvester", "barrier", "gunner", "sentinel", "launcher", "spike", "core")   # buildings a builder cannot stand on (doc 1376)


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Game:
    pass


def _kind(e):
    for k in KINDS:
        if k in e:
            return k


def track(path, seat=None, with_acts=True):
    rp = decode.read_replay(path)
    m = rp.get("map", {})
    g = Game()
    g.W, g.H = m.get("width", 0), m.get("height", 0)
    rows = [r.get("tiles", []) for r in m.get("rows", [])]
    g.env = {}
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            g.env[(x, y)] = v
    live = {}
    g.core = {"A": None, "B": None}
    g.born, g.died = {}, {}
    for c in m.get("cores", []):
        t = "B" if c.get("team", 0) == 1 else "A"
        p = c.get("position", {})
        live[c["id"]] = ("core", p.get("x", 0), p.get("y", 0), 500, t, None)
        g.core[t] = (p.get("x", 0), p.get("y", 0))
        g.born[c["id"]] = (-1, "core", p.get("x", 0), p.get("y", 0), t)
    g.snaps, g.ev = [], []
    for r, turn in enumerate(rp.get("turns", [])):
        ev = {"heals": [], "attacks": [], "shots": [], "hp": [], "removed": [], "placed": [], "moves": [], "builds": []}
        for u in turn.get("updates", []):
            k = next(iter(u)); v = u[k]
            if k == "place_entity":
                e = v.get("entity", {}); kind = _kind(e); sub = e.get(kind, {}) if kind else {}
                p = e.get("position", {})
                t = "B" if e.get("team", 0) == 1 else "A"
                i = e.get("id", 0)
                hp = e.get("hp", 0)
                if i in live:
                    hp = live[i][3]
                live[i] = (kind, p.get("x", 0), p.get("y", 0), hp, t, sub.get("direction"))
                if i not in g.born:
                    g.born[i] = (r, kind, p.get("x", 0), p.get("y", 0), t)
                ev["placed"].append((i, kind, p.get("x", 0), p.get("y", 0), t))
            elif k == "move_builder_bot":
                i = v.get("id", 0)
                if i in live:
                    s = live[i]; to = v.get("to", {})
                    live[i] = (s[0], to.get("x", 0), to.get("y", 0), s[3], s[4], s[5])
                    ev["moves"].append((i, to.get("x", 0), to.get("y", 0)))
            elif k == "update_hp":
                i = v.get("id", 0)
                if i in live:
                    s = live[i]
                    live[i] = (s[0], s[1], s[2], s[3] + v.get("delta", 0), s[4], s[5])
                ev["hp"].append((i, v.get("delta", 0)))
            elif k == "remove_entity":
                i = v.get("id", 0)
                if i in live:
                    ev["removed"].append((i, live[i]))
                    g.died[i] = r
                    del live[i]
            elif k == "builder_heal":
                t = v.get("target", {}); ev["heals"].append((v.get("id", 0), t.get("x", 0), t.get("y", 0)))
            elif k == "builder_build":
                t = v.get("target", {}); ev["builds"].append((v.get("id", 0), t.get("x", 0), t.get("y", 0)))
            elif k == "builder_attack":
                t = v.get("target", {}); ev["attacks"].append((v.get("id", 0), t.get("x", 0), t.get("y", 0)))
            elif k == "fire_turret":
                f, t = v.get("from", {}), v.get("to", {})
                ev["shots"].append((f.get("x", 0), f.get("y", 0), t.get("x", 0), t.get("y", 0)))
        g.snaps.append(dict(live))
        g.ev.append(ev)
    g.n = len(g.snaps)
    D = decode.decode(path, False)
    g.ti = [{t: D["rounds"][r][t]["titanium"] for t in "AB"} for r in range(len(D["rounds"]))]
    g.tic = [{t: D["rounds"][r][t]["titanium_collected"] for t in "AB"} for r in range(len(D["rounds"]))]
    g.result = D["result"]
    g.acts = {}
    if with_acts:
        sc = branch.build_script(path, check_holdout=False)
        g.acts = sc["teams"]
    return g


def at(g, r):
    """snapshot after turn r (clamped); round -1 = start (cores only)."""
    if r < 0:
        return {i: s for i, s in g.snaps[0].items() if s[0] == "core"}
    return g.snaps[min(r, g.n - 1)]


def ents(g, r, kind=None, team=None):
    return [(i, s) for i, s in at(g, r).items() if (kind is None or s[0] == kind) and (team is None or s[4] == team)]


def building_at(g, r, xy):
    for i, s in at(g, r).items():
        if (s[1], s[2]) == xy and s[0] not in ("builder_bot",):
            return i, s
    return None


def other(t):
    return "B" if t == "A" else "A"


def passable(g, r, xy):
    """a builder can stand: not wall/void, no blocking building (core 2x2 covers 4 tiles)."""
    if g.env.get(xy, 1) in (1, 5):
        return False
    for i, s in at(g, r).items():
        if s[0] == "core":
            if s[1] <= xy[0] <= s[1] + 1 and s[2] <= xy[1] <= s[2] + 1:
                return False
        elif s[0] in BLOCK and (s[1], s[2]) == xy:
            return False
    return True


def blockers(g, r):
    """set of blocked tiles at snapshot r (for repeated queries)."""
    b = set()
    for i, s in at(g, r).items():
        if s[0] == "core":
            for dx in (0, 1):
                for dy in (0, 1):
                    b.add((s[1] + dx, s[2] + dy))
        elif s[0] in BLOCK:
            b.add((s[1], s[2]))
    return b


def ok_tile(g, xy, blk):
    return g.env.get(xy, 1) not in (1, 5) and xy not in blk


def bfs_len(g, r, src, goals, avoid=()):
    """walking distance (4-neighbour moves) from src to the nearest of goals; None if unreachable."""
    blk = blockers(g, r)
    goals = set(goals)
    if src in goals:
        return 0
    seen = {src}
    fr = [src]
    d = 0
    while fr:
        d += 1
        nx = []
        for (x, y) in fr:
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                q = (x + dx, y + dy)
                if q in seen or q in avoid or not ok_tile(g, q, blk):
                    continue
                if q in goals:
                    return d
                seen.add(q); nx.append(q)
        fr = nx
    return None


def region_size(g, r, src, cap=200):
    blk = blockers(g, r)
    seen = {src}; fr = [src]
    while fr and len(seen) < cap:
        nx = []
        for (x, y) in fr:
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                q = (x + dx, y + dy)
                if q in seen or not ok_tile(g, q, blk):
                    continue
                seen.add(q); nx.append(q)
        fr = nx
    return len(seen)


def chain_connected(g, r, hxy, team):
    """Physical flow connection of harvester at hxy to a core of `team` at snapshot r: a harvester gives to an adjacent
    (4 cardinal) building; a conveyor passes to the tile it faces; a conveyor takes input from every side but its front,
    a splitter only from its back and gives to front and the two sides (doc 1175-1185); the walk ends on a core tile.
    Returns (connected, path length)."""
    S = at(g, r)
    bt = {}
    for i, s in S.items():
        if s[0] in ("conveyor", "splitter", "core") and s[4] == team:
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bt[(s[1] + dx, s[2] + dy)] = s
            else:
                bt[(s[1], s[2])] = s
    seen = set()
    fr = []
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        q = (hxy[0] + dx, hxy[1] + dy)
        s = bt.get(q)
        if s is None:
            continue
        if s[0] == "core":
            return True, 0
        if s[5] in VEC:
            fx, fy = VEC[s[5]]
            if s[0] == "conveyor" and (q[0] + fx, q[1] + fy) == hxy:
                continue        # faces the harvester
            if s[0] == "splitter" and (q[0] - fx, q[1] - fy) != hxy:
                continue        # a splitter takes input from its back only
        seen.add(q); fr.append(q)
    n = 0
    while fr:
        n += 1
        nx = []
        for q in fr:
            s = bt[q]
            fx, fy = VEC.get(s[5], (0, 0))
            outs = [(q[0] + fx, q[1] + fy)]
            if s[0] == "splitter":
                outs += [(q[0] + fy, q[1] + fx), (q[0] - fy, q[1] - fx)]
            for o in outs:
                t = bt.get(o)
                if t is None or o in seen:
                    continue
                if t[0] == "core":
                    return True, n
                if t[0] == "splitter":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] - gx, o[1] - gy) != q:
                        continue
                elif t[0] == "conveyor":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] + gx, o[1] + gy) == q:
                        continue
                seen.add(o); nx.append(o)
        fr = nx
    return False, None


def removal_cause(g, i, r, ours):
    """why entity i (a removed enemy/own building) vanished in turn r, from that turn's events only."""
    ev = g.ev[r]
    s = None
    for (j, st) in ev["removed"]:
        if j == i:
            s = st
    if s is None:
        return "not removed in turn"
    xy = (s[1], s[2])
    dmg = [d for (j, d) in ev["hp"] if j == i and d < 0]
    if not dmg:
        return "removed without damage (own destroy or self)"
    att = [a for a in ev["attacks"] if (a[1], a[2]) == xy]
    sh = [f for f in ev["shots"] if (f[2], f[3]) == xy]
    srcs = []
    for a in att:
        b = at(g, r - 1).get(a[0]) if r else None
        srcs.append("builder_attack by %s" % (b[4] if b else "?"))
    for f in sh:
        b = None
        for j, st in at(g, r - 1).items() if r else []:
            if (st[1], st[2]) == (f[0], f[1]) and st[0] in ("spike", "gunner", "sentinel", "launcher"):
                b = st
        srcs.append("%s shot by %s" % (b[0] if b else "turret?", b[4] if b else "?"))
    return "damage; " + (", ".join(srcs) if srcs else "source not in turn events")
