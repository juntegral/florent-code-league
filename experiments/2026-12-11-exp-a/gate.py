#!/usr/bin/env python3
"""Gates A and B of one verdict (PREREG.md 3-4) from two sprt.py runs on the same map folder.

  python3 -I experiments/2026-12-11-exp-a/gate.py HEAD.jsonl HEAD_REPDIR BASE.jsonl BASE_REPDIR

A: the GSPRT verdict line is in each run's log (SUMMARY); here: each side's score and pentanomial counts over the pairs
both played. B: per (map, seat) played by both, "lost by sentinel core kill" (losses.py kind core_sentinel) for head
and base; one-sided sign test on the discordant games (head only vs base only). Also: wins, loss kinds, core-shooting
sentinels removed, TLE and traceback totals."""
import json
import math
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from losses import analyse, find_replay  # noqa: E402


def load(res, rep):
    out = {}
    for line in open(res):
        r = json.loads(line)
        if r.get("fail"):
            continue
        k = (r["map"], r["seat"])
        row = {"w": r["winner"] == r["seat"], "cond": r["cond"], "tle": r.get("tle_us", 0) or 0, "tb": r.get("tb", 0) or 0}
        row["kind"] = "win"
        if not row["w"]:
            p = find_replay(rep, r["key"])
            x = analyse(p, r["seat"])
            row["kind"] = ("core_sentinel" if x["sent_share"] >= 0.5 else "core_other") if x["cond"] == "core_destroyed" \
                else x["cond"]
            row["shooters"], row["removed"] = x["core_shooters"], x["shooters_removed"]
        out[k] = row
    return out


def binom_tail(k, n):
    """P(X >= k), X ~ Bin(n, 1/2)."""
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2.0 ** n


def pent(d, maps):
    c = [0] * 5
    for m in maps:
        a, b = d.get((m, "A")), d.get((m, "B"))
        if a and b:
            c[2 * a["w"] + 2 * b["w"]] += 1    # each win 2 points of the pair x 2 (no draws in these runs)
    return c


def main():
    H = load(sys.argv[1], sys.argv[2])
    B = load(sys.argv[3], sys.argv[4])
    both = sorted(set(H) & set(B))
    maps = sorted({m for m, _ in both})
    for name, d in (("head", H), ("base", B)):
        g = [d[k] for k in both]
        kinds = Counter(x["kind"] for x in g)
        print("%s: games %d wins %d (%.3f) kinds %s tle %d tb %d" % (name, len(g), sum(x["w"] for x in g),
              sum(x["w"] for x in g) / float(len(g)), dict(kinds), sum(x["tle"] for x in g), sum(x["tb"] for x in g)))
        print("   pairs (LL,-,split,-,WW) %s" % pent(d, maps))
    h_only = sum(1 for k in both if H[k]["kind"] == "core_sentinel" and B[k]["kind"] != "core_sentinel")
    b_only = sum(1 for k in both if B[k]["kind"] == "core_sentinel" and H[k]["kind"] != "core_sentinel")
    n = h_only + b_only
    p = binom_tail(b_only, n) if n else 1.0
    print("gate B: sentinel core-kill losses head %d base %d; discordant head-only %d base-only %d; one-sided sign p = %.4f"
          % (sum(H[k]["kind"] == "core_sentinel" for k in both), sum(B[k]["kind"] == "core_sentinel" for k in both),
             h_only, b_only, p))
    hw = sum(1 for k in both if H[k]["w"] and not B[k]["w"])
    bw = sum(1 for k in both if B[k]["w"] and not H[k]["w"])
    print("wins: head-only %d base-only %d, two-sided sign p = %.4f" % (hw, bw, min(1.0, 2 * binom_tail(max(hw, bw), hw + bw)) if hw + bw else 1.0))
    for name, d in (("head", H), ("base", B)):
        sh = sum(d[k].get("shooters", 0) for k in both)
        rm = sum(d[k].get("removed", 0) for k in both)
        print("%s: core-shooting enemy sentinels in losses %d, removed %d" % (name, sh, rm))


if __name__ == "__main__":
    main()
