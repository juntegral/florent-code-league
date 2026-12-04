"""Tables for docs/analysis-2026-12-04-variance.md from feat.py and diverge.py output.

  python3 -I experiments/2026-12-04-variance/analyze.py FEAT.jsonl DIVERGE.jsonl > tables.txt"""
import json
import sys
from collections import Counter, defaultdict

VERS = ["135", "136", "137", "138", "139", "140"]


def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def cls(g):
    """Why the game ended as it did, from our side."""
    if g["wc"] == "core_destroyed":
        if g["win"]:
            return "W-corekill"
        h = g["core_hits"]
        tot = sum(h.values()) or 1
        top = max(h, key=h.get) if h else "none"
        return "L-core-" + ("sentinel" if h.get("sentinel", 0) / tot >= 0.5 else top)
    hi = max(g["tc_us"], g["tc_them"]) or 1
    m = abs(g["tc_us"] - g["tc_them"]) / hi
    return ("W" if g["win"] else "L") + ("-tb-close" if m < 0.10 else "-tb-econ")


def cp(g, R, k):
    c = g["cp"].get(str(R))
    return None if c is None else c.get(k)


def main():
    G = load(sys.argv[1])
    D = load(sys.argv[2])
    print("games", len(G), "by version", dict(Counter(g["ver"] for g in G)))
    print("seat check: ours ok", sum(1 for g in G if g["seat_ok"]), "not ok", sum(1 for g in G if g["seat_ok"] is False),
          "none", sum(1 for g in G if g["seat_ok"] is None), "| other side decodes as ours",
          sum(1 for g in G if g["seat_ok_other"]))
    print()
    # ---- Q1 determinism
    print("== Q1 pairs (same file name, two versions)")
    cnt = Counter()
    for d in D:
        uf, tf = d["us_first"], d["them_first"]
        if d["identical"]:
            k = "identical"
        elif uf is None or (tf is not None and tf < uf):
            k = "them_first"
        elif tf is None or uf < tf:
            k = "us_first"
        else:
            k = "same_round"
        cnt[k] += 1
    print(dict(cnt), "same first ids", sum(d["same_ids"] for d in D), "/", len(D))
    tf_rows = [d for d in D if not d["identical"] and (d["us_first"] is None or (d["them_first"] is not None and d["them_first"] < d["us_first"]))]
    for d in tf_rows[:40]:
        print("  them-first", d["key"], d["v1"], d["v2"], "us", d["us_first"], "them", d["them_first"])
    sr = [d for d in D if not d["identical"] and d["us_first"] is not None and d["us_first"] == d["them_first"]]
    for d in sr[:20]:
        print("  same-round", d["key"], d["v1"], d["v2"], d["us_first"])
    # consecutive-version divergence rounds
    print("first divergence (us) between consecutive versions, quartiles:")
    order = ["130", "133", "135", "136", "137", "138", "139", "140"]
    for a, b in zip(order, order[1:]):
        xs = sorted(d["us_first"] for d in D if {d["v1"], d["v2"]} == {a, b} and d["us_first"] is not None)
        if xs:
            print("  %s-%s n=%d min %d q1 %d med %d q3 %d max %d" % (a, b, len(xs), xs[0], xs[len(xs) // 4], xs[len(xs) // 2],
                                                                      xs[3 * len(xs) // 4], xs[-1]))
    print()
    # ---- Q2 cells
    print("== Q2 cells over v135-v140 (W=1)")
    cell = defaultdict(dict)
    by = {}
    for g in G:
        cell[(g["opp"], g["map"])][g["ver"]] = g
        by[(g["ver"], g["opp"], g["map"])] = g
    stab = Counter()
    for k in sorted(cell):
        rs = [cell[k][v]["win"] for v in VERS if v in cell[k]]
        s = "W" if all(rs) else "L" if not any(rs) else "flip"
        stab[s] += 1
        extra = " ".join("%s:%s" % (v, cell[k][v]["win"]) for v in ("130", "133") if v in cell[k])
        print("  %-9s %-9s %-4s %s  [%s]  %s" % (k[0], k[1], s, "".join(str(x) for x in rs),
                                               " ".join(cls(cell[k][v]) for v in VERS if v in cell[k]), extra))
    print(" ", dict(stab))
    print("outcome classes v135-v140:", dict(Counter(cls(g) for g in G if g["ver"] in VERS)))
    print("outcome classes all:", dict(Counter(cls(g) for g in G)))
    print()
    # flips: adjacent version pairs with different results
    print("== Q2 adjacent flips (v135..v140)")
    fl = Counter()
    for k in sorted(cell):
        for a, b in zip(VERS, VERS[1:]):
            if a in cell[k] and b in cell[k] and cell[k][a]["win"] != cell[k][b]["win"]:
                ga, gb = cell[k][a], cell[k][b]
                key = "%s_%s_%s" % (k[0], k[1], ga["seat"])
                dv = [d for d in D if d["key"] == key and {d["v1"], d["v2"]} == {a, b}]
                dv = dv[0] if dv else {}
                L = ga if not ga["win"] else gb
                W = gb if not ga["win"] else ga
                c = cls(L)
                fl[c] += 1
                eco = []
                for R in (100, 200, 400):
                    eco.append("r%d tc %s/%s conn %s/%s" % (R, cp(W, R, "tc_us"), cp(L, R, "tc_us"), cp(W, R, "conn_us"),
                                                            cp(L, R, "conn_us")))
                print("  %-9s %-9s %s->%s  L=v%s %-18s div us r%s them r%s | W/L %s | L hits %s first r%s turns %d" % (
                    k[0], k[1], a, b, L["ver"], c, dv.get("us_first"), dv.get("them_first"), "; ".join(eco),
                    L["core_hits"], L["first_core_hit"], L["turns"]))
    print(" ", dict(fl))


if __name__ == "__main__":
    main()
