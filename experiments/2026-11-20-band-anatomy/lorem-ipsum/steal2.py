#!/usr/bin/env python3
"""Cross-team resource moves (distribute_resources, JS-status) classified by the source building: the sending building
(ours) kind and the ore under it (titanium 2 / voltium 4), and the receiving building (theirs) kind.
Usage: python3 -I steal2.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    D = decode.decode(g["replay"], True); us = g["us"]; them = "B" if us == "A" else "A"
    rows = D["header"]["rows"]
    rp = decode.read_replay(g["replay"])
    at = {}
    for l in D["lifetimes"]:
        if l["kind"] in ("builder_bot", "core"): continue
        at.setdefault((l["x"], l["y"]), []).append(l)
    def owner(x, y, r):
        for l in at.get((x, y), []):
            if l["born"] <= r and (l["died"] is None or l["died"] >= r): return l
        return None
    cnt = {}; first = {}
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "distribute_resources" not in u: continue
            for mv in u["distribute_resources"].get("moves", []):
                a = owner(*decode._pos(mv.get("from")), r); b = owner(*decode._pos(mv.get("to")), r)
                if not a or not b or a["team"] != us or b["team"] != them: continue
                ore = rows[a["y"]][a["x"]]
                k = "%s(ore %s)->%s" % (a["kind"], ore, b["kind"])
                cnt[k] = cnt.get(k, 0) + 1; first.setdefault(k, r)
    row = {"id": g["id"], "W": g["won"], "ours_to_theirs": cnt, "first": first}
    res.append(row); print(json.dumps(row))
json.dump(res, open(sys.argv[2], "w"), indent=1)
