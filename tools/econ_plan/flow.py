"""Per-harvester output counts and per-inlet deliveries in a window (model), to find stalls.
  python3 -I flow.py MAP CX CY ORDER [R0 R1]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board as B  # noqa: E402
import diag  # noqa: E402
import sim as SM  # noqa: E402

m, core = sys.argv[1], (int(sys.argv[2]), int(sys.argv[3]))
seat = diag.load(sys.argv[4], m, core)
r0, r1 = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (300, 900)
b = B.Board(m)
s = SM.Sim(b, core, seat, trace=True)
s.run()
outs = collections.Counter()
inl = collections.Counter()
foot = b.foot(core)
for r in range(r0, r1):
    for f, t in s.moves[r]:
        if b.terrain(*f) in (2, 4):
            outs[f] += 1
        if t in foot:
            inl[f] += 1
n = (r1 - r0) / 4
print("harvester outputs per 4 rounds (1.0 = full):")
for h, c in sorted(outs.items(), key=lambda kv: kv[1]):
    print("  %s %.2f" % (h, c / n))
print("inlet deliveries per round:", {k: round(v / (r1 - r0), 2) for k, v in sorted(inl.items())},
      "total", round(sum(inl.values()) / (r1 - r0), 2))
