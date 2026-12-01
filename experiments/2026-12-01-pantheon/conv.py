"""Conveyors alive by zone (own/center/enemy, side's own view) at r50/r100/r200, Pantheon vs us in us-v-Pantheon games,
and Pantheon in its other games; plus Ti collected r100/r200. python3 -I conv.py > conv.out"""
import collections, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
F = [json.loads(l) for l in open(os.path.join(HERE, "feats.jsonl"))]
def md(v): return st.median(v) if v else "-"
for m in ("fano", "gotland", "hallands", "heimaey", "lofoten", "samso"):
    for grp in ("us", "other"):
        a = collections.defaultdict(list)
        for g in F:
            if g["map"] != m or "Pantheon" not in (g["A"], g["B"]): continue
            us = g["Aus"] or g["Bus"]
            if (grp == "us") != us: continue
            P = "A" if g["A"] == "Pantheon" else "B"; O = "B" if P == "A" else "A"
            for who, X in (("P", P), ("O", O)):
                f = g["sides"][X]
                for r in ("50", "100", "200"):
                    c = f["conv_alive"][r]
                    a[(who, r, "own")].append(c.get("own", 0)); a[(who, r, "center")].append(c.get("center", 0)); a[(who, r, "enemy")].append(c.get("enemy", 0))
                a[(who, "ti100")].append(f["ti_col"]["100"]); a[(who, "ti200")].append(f["ti_col"]["200"])
                a[(who, "h200")].append(sum(f["harv_alive"]["200"].values()))
        if not a: continue
        line = "%-8s vs %-5s n=%d |" % (m, grp, len(a[("P", "ti100")]))
        for who in ("P", "O"):
            line += " %s conv own/cen/enemy r50 %s/%s/%s r100 %s/%s/%s r200 %s/%s/%s; harv r200 %s; Ti r100 %s r200 %s |" % (
                "Pantheon" if who == "P" else "opp", *[md(a[(who, r, z)]) for r in ("50", "100", "200") for z in ("own", "center", "enemy")],
                md(a[(who, "h200")]), md(a[(who, "ti100")]), md(a[(who, "ti200")]))
        print(line)
