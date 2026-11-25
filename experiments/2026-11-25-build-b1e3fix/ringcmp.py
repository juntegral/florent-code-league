"""RING20 vs BASE20 on the 35 ring server games (same puppet, seat, seed), and each against the old ring server game (the old arm =
SHIP3D + the old ring rule, no C1n): the first round the two local games differ in entities or team numbers (store ignored) and in
anything (store included), against the first ring fire. A game with no fire must be identical to BASE20 apart from the store.
  python3 -I experiments/2026-11-25-build-b1e3fix/ringcmp.py"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-25-arg9-material"))
import common9 as common
import branch

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(common.SCRATCH, "b1e3fix")
def rows(p): return branch.state_rows(p)[0]
def first(a, b, store):
    for i in range(min(len(a), len(b))):
        if a[i]["ents"] != b[i]["ents"] or any(a[i][t] != b[i][t] for t in "AB") or (store and a[i]["comm"] != b[i]["comm"]):
            return i
    return None
gs, _ = common.load9()
fires = {r["gid"]: [f[0] for f in r["fires_new"]] for r in json.load(open(os.path.join(HERE, "ringfires.json")))}
for g in sorted([g for g in gs if g["arm"] == "ring"], key=lambda g: (g["map"], g["team"])):
    gid = g["gid"]
    r = rows(os.path.join(W, "ring", gid, "local.replay26")); b = rows(os.path.join(W, "ringbase", gid, "local.replay26")); s = rows(g["path"])
    print("%-9s %-8s %s fires=%-6s ring-vs-base20: all=%-5s nostore=%-5s | base20-vs-oldserver nostore=%-5s | ring-vs-oldserver nostore=%s" % (
        g["team"][:9], g["map"], g["seat"], fires[gid], first(r, b, True), first(r, b, False), first(b, s, False), first(r, s, False)))
