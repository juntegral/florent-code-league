"""k2band: the K2 firing band (live-upstream free cases left) in the world of each K1 model, from fix13_rows.jsonl.gz; v20 games by
the model's own blocking, pkg2 games by pre2 at the model's median lay delay (a model); and the lower-tail band of 7.1.
  python3 -I experiments/2026-11-27-arg13-fix/k2band.py > experiments/2026-11-27-arg13-fix/k2band_log.txt"""
import gzip, json, os, statistics as stt
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "fix13_rows.jsonl.gz"), "rt")]
A = [r for r in rows if r["part"] == "A"]
Cs = [r for r in rows if r["part"] == "C"]
lv = [c for c in Cs if c["free"] and not c["dead_first"]]


def low(n, p, alpha=0.025):
    """the largest band b with P(X < b) <= alpha for X ~ Bin(n, p), and that tail."""
    cdf, b = 0.0, 0
    for k in range(n + 1):
        pk = comb(n, k) * p ** k * (1 - p) ** (n - k)
        if cdf + pk > alpha:
            return k, cdf
        cdf += pk
    return n, cdf


print("$ python3 -I experiments/2026-11-27-arg13-fix/k2band.py > experiments/2026-11-27-arg13-fix/k2band_log.txt\n")
print("live free K2 cases (no K1): %d, games %d / 60" % (len(lv), len(set(c["gid"] for c in lv))))
b, t = low(60, len(set(c["gid"] for c in lv)) / 60.0)
print("  band (60 games): >= %d (P(X < %d) = %.3f)" % (b, b, t))
for vn in ("fixed", "any1"):
    lay = [j["end"][1] - j["first_tg"] for g in A for j in g["var"][vn]["jobs"] if j["end"][0] == "mine"]
    Lm = int(round(stt.median(lay)))
    blk = {g["gid"]: {s["id"]: s["mined"][vn] for s in g["spikes"]} for g in A}
    left = [c for c in lv if not (blk.get(c["gid"], {}).get(c["sid"], False) if c["arm"] == "holdn"
                                  else (c["pre2_r0"] is not None and c["pre2_r0"] + Lm <= c["rp"] - 1))]
    ng = len(set(c["gid"] for c in left))
    b, t = low(60, ng / 60.0)
    print("K1 world `%s` (pkg2 by pre2 at L = %d): cases %d, games %d / 60 (v20 %d / 30), opponents %s; band >= %d (P(X < %d) = %.3f)" % (
        vn, Lm, len(left), ng, len(set(c["gid"] for c in left if c["arm"] == "holdn")),
        sorted(set(c["opp"] for c in left)), b, b, t))
for vn in ("fixed", "any1"):
    ng = sum(1 for g in A if any(m["r0"] <= 150 for m in g["var"][vn]["mines"]))
    b, t = low(60, ng / 30.0)
    print("K1 `%s` firing: %d / 30 v20 games with a mine <= r150; band for 60 PKG4 games >= %d (P(X < %d) = %.3f)" % (vn, ng, b, b, t))
