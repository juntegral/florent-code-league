"""Harvester protection numbers of OUR seat in a run_set.py folder, up to round R (default 150):
  harvesters lost (hp <= 0 before the last round), how many of those died beside an enemy spike (Chebyshev 1, alive),
  enemy spikes placed within Chebyshev 1 of one of our living harvesters, and median rounds from that spike to the
  harvester's death.
  python3 -I experiments/2026-12-02-v16/harvloss.py OUT_DIR [--r 150] [--opp v75]"""
import glob
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

R = int(sys.argv[sys.argv.index("--r") + 1]) if "--r" in sys.argv else 150
OPP = sys.argv[sys.argv.index("--opp") + 1] if "--opp" in sys.argv else None
lost = spk_lost = placed = games = 0
lags = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.r26"))):
    nm = os.path.basename(f)[:-4]
    parts = nm.split("_")
    us, opp = parts[-3], parts[-2]
    if OPP and opp != OPP:
        continue
    games += 1
    dd = decode.decode(f, with_entities=True)
    end = len(dd["rounds"]) - 1
    lf = dd["lifetimes"]
    harv = [x for x in lf if x["team"] == us and x["kind"] == "harvester"]
    espk = [x for x in lf if x["team"] != us and x["kind"] == "spike" and x["born"] <= R]

    def alive(x, r):
        return x["born"] <= r and (x["died"] is None or x["died"] >= r)
    for s in espk:
        if any(alive(h, s["born"]) and abs(h["x"] - s["x"]) <= 1 and abs(h["y"] - s["y"]) <= 1 for h in harv):
            placed += 1
    for h in harv:
        if h["died"] is None or h["died"] > R or h["died"] >= end:
            continue
        lost += 1
        sp = [s for s in espk if alive(s, h["died"]) and abs(h["x"] - s["x"]) <= 1 and abs(h["y"] - s["y"]) <= 1]
        if sp:
            spk_lost += 1
            lags.append(h["died"] - min(s["born"] for s in sp))
print("games %d (r<=%d): harvesters lost %d (%.2f/game), beside an enemy spike %d; enemy spikes placed beside our "
      "harvesters %d (%.2f/game); spike->death median %s rounds" % (
          games, R, lost, lost / max(1, games), spk_lost, placed, placed / max(1, games),
          statistics.median(lags) if lags else "-"))
