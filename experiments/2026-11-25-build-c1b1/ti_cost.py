"""Titanium collected by our seat at r20/r40/r60/r100 on the ring fire games: server game (local.replay26 = the
reproduction), the fixed ring arm before ring_early (fix2) and the final build (fix7). Local reruns against the record
puppet; reference only (the opponent is a puppet after the first divergence).
  python3 -I experiments/2026-11-25-build-c1b1/ti_cost.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa
import decode  # noqa
print("$ python3 -I experiments/2026-11-25-build-c1b1/ti_cost.py")
gs, _ = common.load()
for g in sorted(gs, key=lambda g: g["gid"]):
    W = os.path.join(common.WORK, g["gid"])
    if g["arm"] != "ring" or g["holdout"] or not os.path.isfile(os.path.join(W, "fix7.replay26")):
        continue
    for tag in ("local", "fix2", "fix7"):
        R = decode.decode(os.path.join(W, tag + ".replay26"), False)["rounds"]
        print("%-8s %-6s %s %-5s collected r20/40/60/100 %s" % (g["team"][:8], g["map"], g["seat"], tag,
              [R[r][g["seat"]]["titanium_collected"] if r < len(R) else None for r in (20, 40, 60, 100)]))
