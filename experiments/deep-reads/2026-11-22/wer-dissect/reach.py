#!/usr/bin/env python3
"""Two counts per game (match 746d1c50, our team A), read-only, refuses held-out games (read_wer.refuse):
  in_reach   our conveyors / harvesters / splitters placed on a tile among the 8 neighbours of a live WER spike at the
             time of placement (R-SPK-01: a spike strikes its 8 neighbours every 4 rounds; R-SPK-03), with how many of
             them died while that spike still stood. Counts only. Split by round (<= 150 / later).
  volt       our voltium collected and ammo at rounds 50, 100, 150, 200 and the end; harvesters by ore kind placed
             (tile env 4 = voltium ore, 2 = titanium ore: tools/replay/schema.md TileRow).
Usage: python3 -I experiments/deep-reads/2026-11-22/wer-dissect/reach.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read_wer as RW  # noqa: E402
import decode  # noqa: E402

N8 = RW.N8


def main():
    for n, mp in RW.GAMES:
        feat = json.load(open(os.path.join(RW.ROOT, "ops", "features", "%s_%s.json" % (RW.MID, n))))
        why = RW.refuse(n, feat["map"], feat["teams"])
        if why:
            print("game %d refused: %s" % (n, why))
            continue
        D = decode.decode(os.path.join(RW.REPLAYS, "%s_game_%s.replay26" % (RW.MID, n)), with_entities=True)
        rows = D["header"]["rows"]
        life = D["lifetimes"]
        spikes = [lf for lf in life if lf["kind"] == "spike" and lf["team"] == "B"]
        ours = [lf for lf in life if lf["team"] == "A" and lf["kind"] in RW.LINEK]
        out = {"<=150": [0, 0], ">150": [0, 0]}
        rows_list = []
        for lf in ours:
            b = lf["born"]
            for s in spikes:
                alive = s["born"] < b and (s["died"] is None or s["died"] > b)
                if alive and max(abs(s["x"] - lf["x"]), abs(s["y"] - lf["y"])) <= 1:
                    k = "<=150" if b <= 150 else ">150"
                    out[k][0] += 1
                    died_under = lf["died"] is not None and (s["died"] is None or lf["died"] <= s["died"])
                    out[k][1] += 1 if died_under else 0
                    rows_list.append([b, lf["kind"], lf["x"], lf["y"], lf["died"], [s["x"], s["y"]], s["born"]])
                    break
        print("game %d %s: our line buildings placed in reach of a live WER spike [placed, died while it stood]: %s" % (n, mp, json.dumps(out)))
        for rr in sorted(rows_list)[:40]:
            print("   placed r%d %s (%d,%d) died r%s; spike %s born r%d" % tuple(rr))
        R = D["rounds"]
        for r in (50, 100, 150, 200, len(R) - 1):
            if r < len(R):
                a = R[r]["A"]
                print("   r%d A voltium_collected %d ammo %d voltium %d ti_collected %d" % (r, a["voltium_collected"], a["ammo"], a["voltium"], a["titanium_collected"]))
        hk = {}
        for lf in life:
            if lf["team"] == "A" and lf["kind"] == "harvester":
                env = rows[lf["y"]][lf["x"]]
                hk.setdefault(env, []).append(lf["born"])
        print("   our harvesters placed by tile env (2 Ti ore, 4 voltium ore): %s" % json.dumps({k: sorted(v) for k, v in hk.items()}))


if __name__ == "__main__":
    main()
