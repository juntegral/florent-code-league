#!/usr/bin/env python3
"""v128: where a local puppet game leaves the server game. Prints, per team, the first entities (born, kind, tile) that
are not in the other game at the same round (+-TOL), and Ti collected of both at sample rounds.
  python3 -I div128.py SERVER_REPLAY LOCAL_REPLAY [N=12] [TOL=0]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

a, b = D.decode(sys.argv[1], with_entities=True), D.decode(sys.argv[2], with_entities=True)
N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
TOL = int(sys.argv[4]) if len(sys.argv) > 4 else 0


def ents(d, t):
    return sorted((l["born"], l["kind"], l["x"], l["y"], l["died"]) for l in d["lifetimes"]
                  if l["team"] == t and l["kind"] != "core")


for t in ("A", "B"):
    ea, eb = ents(a, t), ents(b, t)
    sb = {(k, x, y): [r for r, kk, xx, yy, _ in eb if (kk, xx, yy) == (k, x, y)] for _, k, x, y, _ in ea}
    sa = {(k, x, y): [r for r, kk, xx, yy, _ in ea if (kk, xx, yy) == (k, x, y)] for _, k, x, y, _ in eb}
    oa = [e for e in ea if not any(abs(r - e[0]) <= TOL for r in sb.get(e[1:4], []))]
    ob = [e for e in eb if not any(abs(r - e[0]) <= TOL for r in sa.get(e[1:4], []))]
    print("team", t, "server-only", oa[:N])
    print("team", t, "local-only ", ob[:N])
    # builder paths: first round a same-born builder stands elsewhere
    ba = [l for l in a["lifetimes"] if l["team"] == t and l["kind"] == "builder_bot"]
    bb = [l for l in b["lifetimes"] if l["team"] == t and l["kind"] == "builder_bot"]
    for la in ba[:8]:
        lb = next((l for l in bb if l["born"] == la["born"] and (l["x"], l["y"]) == (la["x"], la["y"])), None)
        if lb is None:
            print("  builder born", la["born"], (la["x"], la["y"]), "no local twin")
            continue
        pa = {r: (x, y) for r, x, y in la.get("path", [])}
        pb = {r: (x, y) for r, x, y in lb.get("path", [])}
        cur_a = cur_b = (la["x"], la["y"])
        div = None
        for r in range(la["born"], 1000):
            cur_a = pa.get(r, cur_a)
            cur_b = pb.get(r, cur_b)
            if cur_a != cur_b:
                div = (r, cur_a, cur_b)
                break
        print("  builder born", la["born"], (la["x"], la["y"]), "first path split", div, "died", la["died"], lb["died"])
for r in (50, 100, 150, 200, 250, 300):
    print("r%d ti A %s/%s  B %s/%s" % (r, a["rounds"][min(r, len(a["rounds"]) - 1)]["A"]["titanium_collected"],
                                      b["rounds"][min(r, len(b["rounds"]) - 1)]["A"]["titanium_collected"],
                                      a["rounds"][min(r, len(a["rounds"]) - 1)]["B"]["titanium_collected"],
                                      b["rounds"][min(r, len(b["rounds"]) - 1)]["B"]["titanium_collected"]))
