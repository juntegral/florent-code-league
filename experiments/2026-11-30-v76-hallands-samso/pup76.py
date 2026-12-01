"""Puppet tally (experiments/2026-11-30-gauntlet/run.py SCRATCH/res.jsonl): per cell, per bot, seeds: W/L, Ti us/them,
core kill round; the last run of a (cell, bot, seed) counts.  python3 -I pup76.py RES.jsonl BOT[,BOT ...] [CELLSUBSTR]"""
import collections, json, sys
res, bots = sys.argv[1], sys.argv[2].split(",")
sub = sys.argv[3] if len(sys.argv) > 3 else ""
G = {}
for l in open(res):
    g = json.loads(l)
    G[(g["cell"], g["bot"], g["seed"])] = g
cells = sorted({k[0] for k in G if sub in k[0]})
bad = 0
for c in cells:
    row = []
    for b in bots:
        v = [G[(c, b, s)] for s in (1, 2) if (c, b, s) in G]
        if not v:
            continue
        bad += sum(1 for g in v if g.get("pup_err") or g.get("our_tb") or g.get("our_tle") or g.get("exit"))
        row.append("%s %d/%d %s" % (b, sum(g["winner"] == "us" for g in v), len(v), " ".join(
            "%s%d/%d%s" % ("W" if g["winner"] == "us" else "L", g["ti_us"], g["ti_them"],
                           "" if g["cond"].startswith("tita") else "c%d" % g["turns"]) for g in v)))
    print("%-20s %s" % (c, " | ".join(row)))
print("bad", bad)
