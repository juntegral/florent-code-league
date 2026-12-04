"""Who diverged first in pairs of games with different results (same opponent, map and seat), and seat effects.

  python3 -I experiments/2026-12-04-variance/origin.py FEAT.jsonl DIVERGE.jsonl"""
import json
import sys
from collections import Counter, defaultdict


def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def main():
    G = load(sys.argv[1])
    D = load(sys.argv[2])
    by = {(g["ver"], "%s_%s_%s" % (g["opp"], g["map"], g["seat"])): g for g in G}
    print("== seat per burst (opp: ver->seat)")
    seats = defaultdict(dict)
    for g in G:
        seats[g["opp"]][g["ver"]] = g["seat"]
    for o in sorted(seats):
        print("  %-9s %s" % (o, " ".join("%s:%s" % (v, seats[o][v]) for v in sorted(seats[o]))))
    print("win by seat:", {s: "%d/%d" % (sum(g["win"] for g in G if g["seat"] == s), sum(1 for g in G if g["seat"] == s))
                           for s in ("A", "B")})
    for o in sorted(seats):
        print("  %-9s" % o, {s: "%d/%d" % (sum(g["win"] for g in G if g["seat"] == s and g["opp"] == o),
                                            sum(1 for g in G if g["seat"] == s and g["opp"] == o)) for s in ("A", "B")})
    print()
    print("== pairs with different results (same key)")
    cnt = Counter()
    per_opp = defaultdict(Counter)
    rows = []
    for d in D:
        a, b = by[(d["v1"], d["key"])], by[(d["v2"], d["key"])]
        if a["win"] == b["win"]:
            continue
        uf, tf = d["us_first"], d["them_first"]
        if tf is not None and (uf is None or tf < uf):
            k = "them_first"
        elif uf is not None and (tf is None or uf < tf):
            k = "us_first"
        else:
            k = "same_round"
        cnt[k] += 1
        per_opp[d["key"].split("_")[0]][k] += 1
        rows.append((d["key"], d["v1"], d["v2"], k, uf, tf))
    print(" ", dict(cnt))
    for o in sorted(per_opp):
        print("  %-9s %s" % (o, dict(per_opp[o])))
    # same result pairs too, for the base rate
    same = Counter()
    for d in D:
        a, b = by[(d["v1"], d["key"])], by[(d["v2"], d["key"])]
        if a["win"] != b["win"]:
            continue
        uf, tf = d["us_first"], d["them_first"]
        same["identical" if d["identical"] else "them_first" if tf is not None and (uf is None or tf < uf) else
             "us_first" if uf is not None and (tf is None or uf < tf) else "same_round"] += 1
    print("  pairs with the same result:", dict(same))
    print()
    print("== us-first flip pairs (our code diverged first): key v1 v2 us_first them_first")
    for r in rows:
        if r[3] != "them_first":
            print("  %-20s %s %s %-10s us r%s them r%s" % r)


def seat_within_cells(G):
    """Seat effect inside (opponent, map) cells that have both seats, and per version: B seats and wins."""
    cell = defaultdict(lambda: {"A": [0, 0], "B": [0, 0]})
    for g in G:
        c = cell[(g["opp"], g["map"])][g["seat"]]
        c[0] += g["win"]
        c[1] += 1
    both = {k: v for k, v in cell.items() if v["A"][1] and v["B"][1]}
    diffs = [v["B"][0] / v["B"][1] - v["A"][0] / v["A"][1] for v in both.values()]
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    print("cells with both seats", len(both), "B better", pos, "A better", neg, "equal", len(diffs) - pos - neg,
          "mean diff %.2f" % (sum(diffs) / len(diffs)))
    for v in sorted({g["ver"] for g in G}):
        s = [g for g in G if g["ver"] == v]
        print("  v%s B-seat games %d, wins %d (A %d/%d, B %d/%d)" % (
            v, sum(1 for g in s if g["seat"] == "B"), sum(g["win"] for g in s),
            sum(g["win"] for g in s if g["seat"] == "A"), sum(1 for g in s if g["seat"] == "A"),
            sum(g["win"] for g in s if g["seat"] == "B"), sum(1 for g in s if g["seat"] == "B")))


def expected(G):
    """Per version: wins expected from the other versions' rate in the same (opponent, map, seat) cell (falling back
    to (opponent, seat), then seat), the binomial SD of that expectation, and the residual."""
    import math
    vers = sorted({g["ver"] for g in G})
    tot_res = []
    for v in vers:
        rest = [g for g in G if g["ver"] != v]
        e = var = 0.0
        for g in (g for g in G if g["ver"] == v):
            for key in (lambda h: (h["opp"], h["map"], h["seat"]), lambda h: (h["opp"], h["seat"]), lambda h: h["seat"]):
                s = [h["win"] for h in rest if key(h) == key(g)]
                if len(s) >= 2:
                    break
            p = sum(s) / len(s)
            e += p
            var += p * (1 - p)
        w = sum(g["win"] for g in G if g["ver"] == v)
        tot_res.append(w - e)
        print("  v%s wins %d expected %.1f (sd %.1f) residual %+.1f" % (v, w, e, math.sqrt(var), w - e))
    print("  residual sd over versions %.1f" % math.sqrt(sum(r * r for r in tot_res) / len(tot_res)))


if __name__ == "__main__":
    main()
    print()
    print("== seat effect")
    seat_within_cells(load(sys.argv[1]))
    print()
    print("== expected wins per version from the other versions (cell = opponent, map, seat)")
    expected(load(sys.argv[1]))
