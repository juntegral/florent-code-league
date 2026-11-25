"""Checks: (1) spike set == counts2 filter == counts3 part1 timeline ids; (2) builder attribution vs the independent decode.decode()
build_action events on a seeded sample of 40 spikes; (3) meas4.flow() reachability vs scene.chain_connected for every harvester at
snapshot b-1 of a seeded sample of 25 games; (4) no forbidden map in the output. python3 -I verify4.py"""
import sys, os, json, gzip, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-counts"))
import common, scene, meas4
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import decode

R = [json.loads(l) for l in open(os.path.join(HERE, "out", "preempt.jsonl"))]
fail = 0
print("rows", len(R))
# (1)
S2 = {(s["gid"], s["sid"]) for s in (json.loads(l) for l in gzip.open(os.path.join(HERE, "..", "2026-11-25-arg9-counts2", "out", "spikes.jsonl.gz"), "rt"))
      if s["harvester_rel"] == "before" or s["conveyor_rel"] == "before"}
S4 = {(r["gid"], r["sid"]) for r in R}
print("set vs counts2 filter: equal =", S2 == S4, len(S2), len(S4)); fail += S2 != S4
T3 = set()
for l in gzip.open(os.path.join(HERE, "..", "2026-11-25-arg9-counts3", "out", "timeline.jsonl.gz"), "rt"):
    t = json.loads(l)
    if t.get("part") == "part1":
        T3.add((t["gid"], t["tid"]))
print("counts3 timeline (rows with sid) size", len(T3), "part1 subset-check: S4 == T3 =", S4 == T3); fail += S4 != T3
# (4)
print("forbidden maps in output:", sum(1 for r in R if r["map"] in common.FORBID)); fail += any(r["map"] in common.FORBID for r in R)
gs, _ = common.load()
G = {g["gid"]: g for g in gs}
rng = random.Random(4)
# (2)
bad = 0
for r in rng.sample(R, 40):
    g = G[r["gid"]]
    D = decode.decode(g["path"], False)
    opp = "B" if g["seat"] == "A" else "A"
    ev = [e for e in D["events"] if e[1] == "build_action" and e[0] == r["b"] and (e[6], e[7]) == tuple(r["xy"])]
    ok = len(ev) >= 1 and any(e[2] == r["bid"] and e[3] == opp for e in ev)
    bad += not ok
print("attribution check 40 spikes against decode.decode build_action events: bad =", bad); fail += bad
# (3)
mm = tot = 0
for gid in rng.sample(sorted({r["gid"] for r in R}), 25):
    g = G[gid]
    Gm = scene.track(g["path"], with_acts=False)
    ours = g["seat"]
    for r in [x for x in R if x["gid"] == gid][:3]:
        t = max(r["b"] - 1, 0)
        S = Gm.snaps[t]
        dc, dh = meas4.flow(S, ours)
        for i, s in S.items():
            if s[0] == "harvester" and s[4] == ours:
                ref = scene.chain_connected(Gm, t, (s[1], s[2]), ours)[0]
                # mine: harvester connected iff one of its adjacent accepting tiles has dc
                mine = False
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    q = (s[1] + dx, s[2] + dy)
                    if q in dc:
                        # the tile must accept from the harvester: compare with flow's accept rule via dh==1
                        if dh.get(q) == 1:
                            mine = True
                    # direct to core
                core_adj = any(((s[1] + dx, s[2] + dy) in {(c[1] + a, c[2] + b2) for c in S.values() if c[0] == "core" and c[4] == ours for a in (0, 1) for b2 in (0, 1)}) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)))
                mine = mine or core_adj
                tot += 1
                mm += (mine != ref)
print("flow vs chain_connected: harvesters %d mismatches %d" % (tot, mm)); fail += mm > 0
print("EXIT 1" if fail else "EXIT 0")
