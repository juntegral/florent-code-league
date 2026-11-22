#!/usr/bin/env python3
"""Spikes at the core ring of the four S1' games (read after window.py showed spike duels at d1/d2 in G1, G2 and spawned
builders dying beside the core in G3; written after reading, so it counts what was seen, it does not test a prediction).

Per team t of each game (d = Chebyshev distance to t's 2x2 core block; d = 1 is the 4x4 ring where t's core spawns,
R-CORE-02, and where the other team may not build a spike, R-SPK-02; d = 2 is the nearest tile the other team may use):
  corner spikes   t's spikes placed on the 4 corner tiles of its own 4x4 block (d = 1, both offsets 2 or -1), with rounds.
  cover           the d = 2 tiles adjacent to at least one live t corner spike, as a share of the in-map d = 2 tiles, at
                  round 10 and round 100 (a spike strikes its 8 neighbours, R-SPK-01, R-SPK-03).
  enemy d2 spikes spikes of the other team placed at d = 2 of t's core: born, died (None = alive at the end), lifetime,
                  whether a t spike was adjacent (8 neighbours) when it died.
  spawned deaths  t builders removed at d <= 2 of t's core within 12 rounds of their birth (a fresh builder killed beside
                  its own core: 12 rounds = 3 spike periods).
Usage: python3 -I experiments/scout/2026-11-22-S1p/ring.py > experiments/scout/2026-11-22-S1p/ring.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
from read_s1p import GAMES, REPLAYS, cheb_block, refuse  # noqa: E402


def main():
    for nid, fname, mid, n in GAMES:
        feat = json.load(open(os.path.join(ROOT, "ops", "features", "%s_%s.json" % (mid, n))))
        why = refuse(mid, n, feat["map"], feat["teams"])
        if why:
            print(nid, "refused", why)
            continue
        D = decode.decode(os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n)), with_entities=True)
        W, H = D["header"]["width"], D["header"]["height"]
        rows = D["header"]["rows"]
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        L = D["lifetimes"]
        N = D["result"]["turns"]
        print("%s %s map %s (%s = %s)" % (nid, mid[:8], feat["map"], "A" if feat["teams"]["A"]["team_name"] == fname else "B", fname))
        for t in "AB":
            o = "B" if t == "A" else "A"
            cx, cy = cores[t]
            corners = {(cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)}
            mine_sp = [lf for lf in L if lf["team"] == t and lf["kind"] == "spike"]
            cs = [lf for lf in mine_sp if (lf["x"], lf["y"]) in corners]
            d2 = [(x, y) for x in range(W) for y in range(H) if cheb_block((x, y), cores[t]) == 2
                  and y < len(rows) and x < len(rows[y]) and rows[y][x] not in ("1", "5")]

            def cover(r):
                live = [lf for lf in cs if lf["born"] <= r and (lf["died"] is None or lf["died"] > r)]
                c = sum(1 for p in d2 if any(max(abs(p[0] - lf["x"]), abs(p[1] - lf["y"])) <= 1 for lf in live))
                return "%d/%d" % (c, len(d2))
            print("  team %s (%s): corner spikes %s; d2 cover r10 %s r100 %s" % (
                t, feat["teams"][t]["team_name"], [(lf["x"], lf["y"], lf["born"], lf["died"]) for lf in cs], cover(10), cover(100)))
            en = [lf for lf in L if lf["team"] == o and lf["kind"] == "spike" and cheb_block((lf["x"], lf["y"]), cores[t]) == 2]
            rows_ = []
            for lf in en:
                adj = None
                if lf["died"] is not None:
                    adj = any(max(abs(m["x"] - lf["x"]), abs(m["y"] - lf["y"])) <= 1 and m["born"] <= lf["died"]
                              and (m["died"] is None or m["died"] >= lf["died"]) for m in mine_sp)
                life = (lf["died"] if lf["died"] is not None else N) - lf["born"]
                rows_.append((lf["x"], lf["y"], lf["born"], lf["died"], life, adj))
            print("    enemy spikes at d2: %d, lifetimes %s" % (len(rows_), [r[4] for r in rows_]))
            for r_ in rows_:
                print("      at (%d,%d) born r%d died %s life %d own spike adjacent at death %s" % r_)
            sd = [lf for lf in L if lf["team"] == t and lf["kind"] == "builder_bot" and lf["died"] is not None
                  and lf["died"] - lf["born"] <= 12 and cheb_block((lf["last_x"], lf["last_y"]), cores[t]) <= 2 and lf["born"] > 0]
            nb = sum(1 for lf in L if lf["team"] == t and lf["kind"] == "builder_bot")
            print("    builders spawned %d; died within 12 rounds of birth at d<=2: %d %s" % (
                nb, len(sd), [(lf["born"], lf["died"]) for lf in sd]))


if __name__ == "__main__":
    main()
