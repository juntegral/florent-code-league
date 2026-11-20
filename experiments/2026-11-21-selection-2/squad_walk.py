#!/usr/bin/env python3
"""Where our builders were between GO and PLACE in two read games of the v10 server verdict (D1 Flotte senja loss, D5 5m tjorn
win): position every 4 rounds, Chebyshev distance to the enemy core block, and deaths. Reading aid for selection-argument-2
(why the first arrival report came 51 rounds after GO on an 11-round trip).
  python3 -I experiments/2026-11-21-selection-2/squad_walk.py > experiments/2026-11-21-selection-2/squad_walk.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for d in ("2026-11-20-replay-reading", "2026-11-21-v10-local", "2026-11-21-v10-server"):
    sys.path.insert(0, os.path.join(ROOT, "experiments", d))
import plan  # noqa: E402
import rr  # noqa: E402
import scene_server  # noqa: E402

decode = rr.decode
WANT = (("f0ee82b7", 1), ("35ae0100", 5))


def cheb_block(x, y, ex, ey):
    return max(max(ex - x, 0, x - (ex + 1)), max(ey - y, 0, y - (ey + 1)))


def main():
    for g in scene_server.games():
        if g["version"] != 9 or not any(g["match_id"].startswith(m) and g["n"] == n for m, n in WANT):
            continue
        path = rr.open_game(g)
        us = g["us"]
        them = "B" if us == "A" else "A"
        D = decode.decode(path, with_entities=True)
        ec = next(c for c in D["header"]["cores"] if c["team"] == them)
        oc = next(c for c in D["header"]["cores"] if c["team"] == us)
        ex, ey = ec["pos"]
        rows = plan.plan_rows(g)
        go = next(x["r"] for x in rows if x["phase"] == 1)
        pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), len(rows) - 1)
        st = plan.store(path, us)
        print("%s %s %s our core %s enemy core %s GO r%d PLACE r%d squad mask at GO+1: %s" % (
            g["opponent"], g["map"], "W" if g["won"] else "L", oc["pos"], ec["pos"], go, pl, bin(st[go + 1][11] & 127)))
        bs = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"
              and lf["born"] <= pl and (lf["died"] is None or lf["died"] >= go)]
        for lf in bs:
            pth = lf.get("path") or []
            line = []
            for r in range(go, pl + 1, 4):
                if r < lf["born"] or (lf["died"] is not None and r >= lf["died"]):
                    line.append("   --   ")
                    continue
                x, y = lf["x"], lf["y"]
                for q in pth:
                    if q[0] > r:
                        break
                    x, y = q[1], q[2]
                line.append("%2d,%2d:%-2d" % (x, y, cheb_block(x, y, ex, ey)))
            print("  id..%04d born r%-3d died %-4s | %s" % (lf["id"] % 10000, lf["born"], lf["died"], " ".join(line)))
        # enemy buildings (walls of barriers, spikes) between: enemy barriers/spikes standing at GO within Chebyshev 9 of their core
        eb = {}
        for lf in D["lifetimes"]:
            if lf["team"] == them and lf["kind"] in ("barrier", "spike", "gunner", "sentinel", "launcher") and lf["born"] <= pl \
                    and (lf["died"] is None or lf["died"] > go) and cheb_block(lf["x"], lf["y"], ex, ey) <= 9:
                eb[lf["kind"]] = eb.get(lf["kind"], 0) + 1
        print("  enemy barriers/turrets alive in [GO, PLACE] within Chebyshev 9 of their core:", sorted(eb.items()))
        acts = {}
        for e in D["events"]:
            if go <= e[0] <= pl and e[1] in ("build_action", "heal", "attack") and e[3] == us:
                acts.setdefault(e[2] % 10000, {}).setdefault(e[1], 0)
                acts[e[2] % 10000][e[1]] += 1
        print("  our builders' actions in [GO, PLACE] by id:", sorted(acts.items()))


if __name__ == "__main__":
    main()
