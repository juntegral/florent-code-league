"""What each side placed up to round R in the games of a run_set.py folder (games that lasted past R).
  python3 -I experiments/2026-12-02-v16/buildmix.py OUT_DIR [OPP] [R=150]"""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

d = sys.argv[1]
opp = sys.argv[2] if len(sys.argv) > 2 else ""
R = int(sys.argv[3]) if len(sys.argv) > 3 else 150
tot = {"us": {}, "them": {}}
n = 0
for f in sorted(glob.glob(os.path.join(d, "*%s_*.r26" % opp))):
    nm = os.path.basename(f)[:-4]
    us = nm.split("_")[-3]
    dd = decode.decode(f)
    if len(dd["rounds"]) < R:
        continue
    n += 1
    for ev in dd["events"]:
        if ev[1] == "place" and ev[0] <= R:
            side = "us" if ev[3] == us else "them"
            tot[side][ev[4]] = tot[side].get(ev[4], 0) + 1
print(n, "games lasting past r%d" % R)
for side in tot:
    print(side, " ".join("%s:%.1f" % (k, v / max(n, 1)) for k, v in sorted(tot[side].items(), key=lambda kv: -kv[1])))
