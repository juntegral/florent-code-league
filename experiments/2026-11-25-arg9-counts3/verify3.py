"""Spot check of meas3 rows against raw per-turn events (3 rows per cause). python3 -I verify3.py"""
import sys, os, json, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meas3, common, scene
rows = [json.loads(l) for l in open(os.path.join(HERE, "out", "timeline.jsonl"))]
gs, _ = common.load()
P = {g["gid"]: g for g in gs}
random.seed(7)
for cause in ("gunner", "spike", "removed_no_damage"):
    sub = [r for r in rows if r["part"] == "part1" and r["cause"] == cause]
    for r in random.sample(sub, 2):
        g = P[r["gid"]]
        G = scene.track(g["path"], with_acts=False)
        d = r["d"]
        print(cause, r["gid"], "tid", r["tid"], "xy", r["xy"], "b", r["b"], "d", d)
        print("  hp events on tid at d:", [h for h in G.ev[d]["hp"] if h[0] == r["tid"]], "removed:", [x[0] for x in G.ev[d]["removed"] if x[0] == r["tid"]])
        print("  shots on tile at d:", [s for s in G.ev[d]["shots"] if [s[2], s[3]] == r["xy"]])
        print("  hp before:", G.snaps[d - 1][r["tid"]][3], "builder within 2 at arrive:", r["arrive"],
              [ (s[1], s[2]) for s in G.snaps[r["arrive"]].values() if s[0] == "builder_bot" and s[4] == g["seat"] and max(abs(s[1]-r["xy"][0]), abs(s[2]-r["xy"][1])) <= 2] if r["arrive"] is not None else None)
print("EXIT 0")
