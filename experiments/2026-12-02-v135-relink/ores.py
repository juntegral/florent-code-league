"""Ore-level supply-line downtime from measure.py rows. python3 -I ores.py ROWS.jsonl [--by res|opp|mapseat] [--cap R]
A Ti ore tile that delivered once (a harvester of the side on it reached the core) is down while no harvester of the side
on it reaches the core. Per down period: start reason (harv_cut: my harvester stands there but is cut; empty: nothing
stands there; enemy_harv), whether an enemy harvester stood on it during the period (taken), and the end (recovered
after k rounds, or open at the game end / core death).
Columns per group: games; down periods per game (harv_cut / empty start); recovered share; median recovery rounds;
Ti-ore down rounds per game within the cap (default the game end) by distance band <=4 / 5+ of the core; Ti lost per game
(2.5 per down round, R-HAR-02 + STACK_SIZE 10); taken share."""
import json, statistics as st, sys
from collections import defaultdict


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    rows = [r for r in rows if "error" not in r]
    by = sys.argv[sys.argv.index("--by") + 1] if "--by" in sys.argv else None
    cap = int(sys.argv[sys.argv.index("--cap") + 1]) if "--cap" in sys.argv else None
    gr = defaultdict(list)
    for r in rows:
        if by == "res":
            k = {1.0: "usW", 0.0: "usL", 0.5: "T"}[r["us"]]
        elif by == "opp":
            k = r["opp"]
        elif by == "mapseat":
            k = "%s %s" % (r["map"], r["side"] if r.get("who") != "opp" else ("B" if r["side"] == "A" else "A"))
        else:
            k = "all"
        gr[k].append(r)
    print("| group | games | down/g | cut-start | empty-start | recovered | rec_med | down_rnd<=4/g | down_rnd5+/g | Ti lost/g | taken |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for k in sorted(gr):
        rs = gr[k]
        n = cut = emp = rec = tk = 0
        recs = []
        dn = defaultdict(int)
        for r in rs:
            end = min(r["turns"], cap) if cap else r["turns"]
            for o in r.get("ores", []):
                if o["ore"] != "Ti":
                    continue
                for d in o["down"]:
                    s, e, why = d[0], d[1], d[2]
                    if s >= end:
                        continue
                    n += 1
                    cut += why == "harv_cut"
                    emp += why == "empty"
                    tk += len(d) > 3
                    if e is not None:
                        rec += 1
                        recs.append(e - s)
                    ee = end if e is None else min(e, end)
                    dn["<=4" if o["dist"] <= 4 else "5+"] += ee - s
        g = max(1, len(rs))
        print("| %s | %d | %.1f | %.1f | %.1f | %.2f | %s | %d | %d | %d | %.2f |" % (
            k, len(rs), n / g, cut / g, emp / g, rec / max(1, n), st.median(recs) if recs else "-",
            dn["<=4"] / g, dn["5+"] / g, 2.5 * (dn["<=4"] + dn["5+"]) / g, tk / max(1, n)))


if __name__ == "__main__":
    main()
