"""extra counts: distinct cutting spikes behind the first cuts (one spike can cut the chain of several harvesters), and oresund.
  python3 -I experiments/2026-11-27-cut-count/extra.py > experiments/2026-11-27-cut-count/extra.md"""
import gzip, json, os, statistics
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows_ours.jsonl.gz"), "rt")]
print("$ python3 -I experiments/2026-11-27-cut-count/extra.py > experiments/2026-11-27-cut-count/extra.md\n")
for lim in (150, None):
    sp = Counter()
    n = 0
    for r in rows:
        if not r["is_us"] or r["map"] == "oresund":
            continue
        for h in r["res"]["harv"]:
            if h["cuts"]:
                cu = h["cuts"][0]
                if cu["cause"] == "core_destroyed" or (lim and cu["r"] > lim):
                    continue
                if cu["cause"] == "spike" and cu.get("spike"):
                    sp[(r["gid"], r["side"], cu["spike"]["id"])] += 1
                    n += 1
    print("first cuts by spike %s: %d, distinct cutting spikes %d, harvesters per spike %s; spikes cutting >= 2 harvesters: %d" % (
        "<= r150" if lim else "whole game", n, len(sp), dict(Counter(sp.values())), sum(1 for v in sp.values() if v >= 2)))
o = [r for r in rows if r["is_us"] and r["map"] == "oresund"]
print("oresund our sides: %d, Ti harvesters (ids churn: pulse rebuilds) %d, cut events %d, enemy spikes seen %d" % (
    len(o), sum(len(r["res"]["harv"]) for r in o), sum(1 for r in o for h in r["res"]["harv"] for c in h["cuts"] if c["cause"] != "core_destroyed"), sum(len(r["res"]["spikes"]) for r in o)))
