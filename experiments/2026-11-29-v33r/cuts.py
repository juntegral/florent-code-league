"""Cuts and relinks of local games (fact, not a gate): per replay and side, the cut events of experiments/2026-11-27-cut-count
cutlib (a Ti harvester connected at r-1, standing and not connected at r), how many were connected again later (reconn_r)
in the game and within 30 rounds, with r <= 150 counts beside. Readable maps only (the caller's rows).
  python3 -I experiments/2026-11-29-v33r/cuts.py ROWS.jsonl   (rows: {"replay", "seat", "tag", "map", "seed"})"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-cut-count"))
import cutlib  # noqa: E402

rows = [json.loads(l) for l in open(sys.argv[1])]
print("$ python3 -I experiments/2026-11-29-v33r/cuts.py %s" % sys.argv[1])
agg = {}
for rw in rows:
    a = cutlib.analyze(rw["replay"], rw["seat"])
    cuts = [c for h in a["harv"] for c in h["cuts"]]
    n = len(cuts)
    re = sum(1 for c in cuts if c.get("reconn_r") is not None)
    re30 = sum(1 for c in cuts if c.get("reconn_r") is not None and c["reconn_r"] - c["r"] <= 30)
    n150 = sum(1 for c in cuts if c["r"] <= 150)
    re150 = sum(1 for c in cuts if c["r"] <= 150 and c.get("reconn_r") is not None and c["reconn_r"] <= 150)
    print("%-5s %-9s seat %s  cuts %-3d relinked %-3d (<=30 rounds %d)  r<=150: cuts %d relinked by r150 %d" % (
        rw["tag"], rw["map"], rw["seat"], n, re, re30, n150, re150))
    g = agg.setdefault(rw["tag"], [0, 0, 0, 0, 0])
    for i, v in enumerate((n, re, re30, n150, re150)):
        g[i] += v
for t, g in sorted(agg.items()):
    print("%s: cuts %d, relinked %d (<=30 rounds %d); r<=150 cuts %d, relinked by r150 %d" % (t, *g))
