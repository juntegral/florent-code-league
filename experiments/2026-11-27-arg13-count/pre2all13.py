"""pre2all13: the pre2 cover if the core counted every core-reach belt (not only delivering Ti paths): union of empty Chebyshev-2 tiles
8-adjacent to core-reach belts over r <= 150 (cover13 rows), against the live-path pre2 (policy13 rows). No replay opened.
  python3 -I experiments/2026-11-27-arg13-count/pre2all13.py > experiments/2026-11-27-arg13-count/pre2all13.md"""
import gzip, json, os, statistics as stt
HERE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
cores = {}
for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt"):
    r = json.loads(l)
    if r["is_us"]:
        cores[r["gid"]] = [tuple(c) for c in r["res"]["core"]]
g13 = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13.jsonl.gz"), "rt")]
p13 = {json.loads(l)["gid"]: json.loads(l) for l in gzip.open(os.path.join(HERE, "rows13p.jsonl.gz"), "rt")}
a, b, ya, yb = [], [], [], []
for g in g13:
    if g["map"] == "oresund":
        continue
    core = cores[g["gid"]]
    d2 = [c for c in g["cover"] if min(max(abs(c["t"][0] - q[0]), abs(c["t"][1] - q[1])) for q in core) == 2]
    a.append(len(d2)); ya.append(sum(1 for c in d2 if c["yield_r"]))
    b.append(p13[g["gid"]]["pol"]["pre2"]["n"]); yb.append(p13[g["gid"]]["pol"]["pre2"]["yield"])
print("$ python3 -I experiments/2026-11-27-arg13-count/pre2all13.py > experiments/2026-11-27-arg13-count/pre2all13.md\n")
print("non-oresund games:", len(a))
print("pre2 over every core-reach belt: mines per game median %s (Q1-Q3 %s), later built on by us median %s" % (stt.median(a), stt.quantiles(a, n=4), stt.median(ya)))
print("pre2 over delivering Ti paths:   mines per game median %s (Q1-Q3 %s), later built on by us median %s" % (stt.median(b), stt.quantiles(b, n=4), stt.median(yb)))
