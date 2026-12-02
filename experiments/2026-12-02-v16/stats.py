"""Per-game numbers at checkpoints for a run_set.py folder: ours vs theirs harvesters / Ti collected / core hp / units.
  python3 -I experiments/2026-12-02-v16/stats.py OUT_DIR [OPP] [ROUNDS=50,100,150]"""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

d = sys.argv[1]
opp = sys.argv[2] if len(sys.argv) > 2 else ""
cps = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "50,100,150").split(",")]
agg = {c: [0, 0, 0, 0, 0] for c in cps}
for f in sorted(glob.glob(os.path.join(d, "*%s_1.r26" % opp))):
    n = os.path.basename(f)[:-4]
    seat = n.split("_")[-3]
    us, th = (seat, "B" if seat == "A" else "A")
    dd = decode.decode(f)
    rs = dd["rounds"]
    out = []
    for c in cps:
        if c >= len(rs):
            out.append("   -   ")
            continue
        a, b = rs[c][us], rs[c][th]
        ha, hb = a["kinds"].get("harvester", 0), b["kinds"].get("harvester", 0)
        out.append("%2d/%2d %4d/%4d %3d/%3d" % (ha, hb, a["titanium_collected"], b["titanium_collected"], a["core_hp"],
                                                b["core_hp"]))
        agg[c][0] += 1
        agg[c][1] += ha
        agg[c][2] += hb
        agg[c][3] += a["titanium_collected"]
        agg[c][4] += b["titanium_collected"]
    print("%-28s %s %s r%d" % (n, " | ".join(out), dd["result"]["winner"] == us and "W" or "L", len(rs)))
for c in cps:
    k = agg[c][0] or 1
    print("r%d games %d harv %.1f/%.1f coll %.0f/%.0f" % (c, agg[c][0], agg[c][1] / k, agg[c][2] / k, agg[c][3] / k,
                                                         agg[c][4] / k))
