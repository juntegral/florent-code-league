#!/usr/bin/env python3
"""The small counts verdict.md cites outside the main tables (saved so they can be rerun):
 (a) Pantheon fano, v11 against v10 on the same block: our builders, titanium and core HP every 50 rounds, and enemy shots
     or builder attacks on our core tiles per 50 rounds (verdict.md 2.1);
 (b) unreachable (latency 2) hit episodes that were healed and held: first hit, number of hits, first heal (2.4);
 (c) rebuilds inside a live enemy spike's reach: whether the kill was a spike kill, alerts on the tile, R_REOPEN on the tile
     in [kill - 40, place], the builder healed it in the 20 rounds before (2.5);
 (d) Big O heimaey (B3): our builders' positions r20-r35 and the damage on (9,5) (4절, deep read B3).
  python3 -I experiments/2026-11-21-v11-server/extra_counts.py > extra_counts.txt"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

G = games_v11.games()
print("(a) Pantheon fano")
for g in G:
    if g["opponent"] == "Pantheon" and g["map"] == "fano" and g["version"] in (10, 9):
        D = rr.decode.decode(rr.open_game(g), with_entities=True)
        us = g["us"]
        them = "B" if us == "A" else "A"
        cx, cy = next(c for c in D["header"]["cores"] if c["team"] == us)["pos"]
        fp = {(cx + a, cy + b) for a in (0, 1) for b in (0, 1)}
        c = collections.Counter()
        for e in D["events"]:
            if e[1] == "attack" and e[3] == them and (e[6], e[7]) in fp:
                c[("builder", e[0] // 50 * 50)] += 1
            if e[1] == "fire" and e[2] == them and (e[6], e[7]) in fp:
                c[(e[3], e[0] // 50 * 50)] += 1
        print("  %s %s r%d: core hits %s" % (games_v11.NAME[g["version"]], "W" if g["won"] else "L", len(D["rounds"]) - 1, sorted(c.items())))
        print("     (round, builders, titanium, core hp): %s" % [(r, D["rounds"][r][us]["kinds"].get("builder_bot", 0),
                                                              D["rounds"][r][us]["titanium"], D["rounds"][r][us]["core_hp"])
                                                             for r in range(0, len(D["rounds"]), 50)])
rows = [json.loads(l) for l in open(os.path.join(HERE, "scene_v11.jsonl"))]
print("(b) unreachable, healed and held (v11)")
for s in rows:
    if s["meta"]["map"] == "oresund":
        continue
    for e in s["hits"]:
        if not e["reachable"] and not e["spike"] and e["heals"] and e["held"]:
            print("  %s %s tile (%d,%d): first hit r%d, hits %d, first heal r%s, d_near %s, hp0 %s" % (
                s["meta"]["opponent"], s["meta"]["map"], e["x"], e["y"], e["r0"], e["n"], e["heal_first"], e["d_near"], e["hp0"]))
print("(c) rebuilds inside a live enemy spike's reach (v11)")
for s in rows:
    for d in s["rebuild_in_spike_detail"]:
        al = [(a["r"], a["resp"]) for a in s["alert_eps"] if tuple(a["tile"]) == (d["x"], d["y"])]
        kl = [k for k in s["kills"] if (k["x"], k["y"], k["r"]) == (d["x"], d["y"], d["kill_r"])]
        rep = [p for p in s["reopen_reports"] if (p["x"], p["y"]) == (d["x"], d["y"]) and d["kill_r"] - 40 <= p["r"] <= d["place_r"]]
        print("  %s %s (%d,%d): kill r%d (spike kill %s, hit %s), place r%d, alerts on tile %s, R_REOPEN %s, by the tile's healer %s" % (
            s["meta"]["opponent"], s["meta"]["map"], d["x"], d["y"], d["kill_r"], [k["spike"] for k in kl], [k["hit"] for k in kl],
            d["place_r"], al, rep, d["by_healer"]))
print("(d) Big O heimaey v11: builders r20-r35, damage on (9,5)")
g = next(x for x in G if x["gid"] == "7f7483dd-2361-4e6e-8a7f-1162531b246a_6")
p = rr.open_game(g)
us = g["us"]
D = rr.decode.decode(p, with_entities=True)
st = scene.store_series(rr.decode.read_replay(p), us)
num = {}
for c in st:
    if c[2]:
        num[c[2]] = c[3] & 63
life = [lf for lf in D["lifetimes"] if lf["kind"] == "builder_bot"]


def pos(lf, r):
    x, y = lf["x"], lf["y"]
    for pr, px, py in lf.get("path", []):
        if pr > r:
            break
        x, y = px, py
    return x, y


for r in range(20, 36):
    ours = " ".join("#%s@%s" % (num.get(lf["id"] & 0xFFFFFFFF, "?"), pos(lf, r)) for lf in life if lf["team"] == us
                    and lf["born"] <= r and (lf["died"] is None or lf["died"] > r))
    near = " ".join("e@%s" % (pos(lf, r),) for lf in life if lf["team"] != us and lf["born"] <= r
                    and (lf["died"] is None or lf["died"] > r) and abs(pos(lf, r)[0] - 9) + abs(pos(lf, r)[1] - 5) <= 1)
    print("  r%d ours %s | enemy builders orthogonal to (9,5): %s" % (r, ours, near))
print("  damage on (9,5): %s" % [(e[0], e[8]) for e in D["events"] if e[1] == "damage" and (e[5], e[6]) == (9, 5) and e[3] == us])
