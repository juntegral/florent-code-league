"""For each Ti harvester of TEAM (first placement on its tile), the inlet load just before it was built and the inlets it
feeds at round R_END (same flow rules as out/flow.py). Shows harvesters added to lines that already carried >= 4.
python3 -I out/joinfull.py REPLAY TEAM R_END"""
import os, sys, runpy, io, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "replay"))
from render import Game
V = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
g = Game(sys.argv[1]); T = sys.argv[2]; RE = int(sys.argv[3])

def model(R):
    ents = g.entities(R)
    core = [e for e in ents if e["kind"] == "core" and e["team"] == T][0]
    foot = {(core["x"] + a, core["y"] + b) for a in (0, 1) for b in (0, 1)}
    belt = {(e["x"], e["y"]): (e["kind"], (e["dir"] or "").lower()) for e in ents if e["team"] == T and e["kind"] in ("conveyor", "splitter")}
    harv = [(e["x"], e["y"]) for e in ents if e["team"] == T and e["kind"] == "harvester"]
    def outs(t):
        k, d = belt[t]
        if d not in V: return []
        dx, dy = V[d]; o = [(t[0] + dx, t[1] + dy)]
        if k == "splitter": o += [(t[0] + dy, t[1] + dx), (t[0] - dy, t[1] - dx)]
        return o
    def acc(t, f):
        k, d = belt[t]
        if d not in V: return False
        dx, dy = V[d]
        return f == (t[0] - dx, t[1] - dy) if k == "splitter" else f != (t[0] + dx, t[1] + dy)
    memo = {}
    def reach(t, st=()):
        if t in memo: return memo[t]
        if t in st: return set()
        r = set()
        for o in outs(t):
            if o in foot: r.add(t)
            elif o in belt and acc(o, t): r |= reach(o, st + (t,))
        memo[t] = r; return r
    feeds = {}
    for h in harv:
        rs = set()
        for dx, dy in V.values():
            n = (h[0] + dx, h[1] + dy)
            if n in belt and acc(n, h): rs |= reach(n)
        feeds[h] = rs
    load = {}
    for h, rs in feeds.items():
        for i in rs: load[i] = load.get(i, 0) + 1
    return feeds, load

first = {}
for e in sorted(g.d["lifetimes"], key=lambda e: e["born"]):
    if e["team"] == T and e["kind"] == "harvester" and g.rows[e["y"]][e["x"]] == "2" and (e["x"], e["y"]) not in first:
        first[(e["x"], e["y"])] = e["born"]
fe, le = model(RE)
over = 0; n = 0
for h, b in sorted(first.items(), key=lambda kv: kv[1]):
    if b < 1 or h not in fe: continue
    fb, lb = model(b - 1)
    ins = fe[h]
    pre = max([lb.get(i, 0) for i in ins] or [0])
    n += 1
    tag = ""
    if ins and pre >= 4:
        over += 1; tag = "  <- joined a line already at >= 4"
    print("r%3d %s feeds %s at r%d; load of that inlet before: %d%s" % (b, h, sorted(ins), RE, pre, tag))
print("harvesters %d, built onto an inlet already at >= 4: %d" % (n, over))
