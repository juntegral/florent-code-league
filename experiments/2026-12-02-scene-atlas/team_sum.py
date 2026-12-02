#!/usr/bin/env python3
"""Team-level numbers for the scene atlas (scene_ext.py output): per cell (map, our seat) our record, Ti curves, their
opening (first builds by round), and team-wide answers (mine sensing, what kills our raiders / our spikes on their half).

  python3 -I team_sum.py IN.jsonl [--min-ver N] [--cell MAP SEAT]"""
import json
import sys
from collections import Counter, defaultdict


def med(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def main():
    a = sys.argv[1:]
    minv = int(a[a.index("--min-ver") + 1]) if "--min-ver" in a else 0
    cell = (a[a.index("--cell") + 1], a[a.index("--cell") + 2]) if "--cell" in a else None
    games = [json.loads(l) for l in open(a[0])]
    games = [g for g in games if g["ver"] >= minv]
    cells = defaultdict(list)
    for g in games:
        cells[(g["map"], g["us"])].append(g)
    print("== cells: us W-L, recent(v>=80) W-L, Ti r100 / r200 / end median us-them, their harvesters by r100, their builders by r100, cond")
    for k in sorted(cells):
        if cell and k != cell:
            continue
        gl = cells[k]
        w = sum(g["res"] == 1.0 for g in gl)
        rc = [g for g in gl if g["ver"] >= 80]
        wr = sum(g["res"] == 1.0 for g in rc)

        def t(r, i):
            return med([g["ti"].get(r, g["ti"]["end"])[i] for g in gl])
        hv100 = med([sum(h[0] <= 100 for h in g["hv"]) for g in gl])
        b100 = med([sum(b["b"] <= 100 for b in g["bb"]) for g in gl])
        cond = Counter((g["cond"] or "?")[:8] for g in gl)
        print("%s %s: %d-%d (recent %d-%d) Ti r100 %s-%s r200 %s-%s end %s-%s | their hv r100 %s, builders r100 %s | %s" % (
            k[0], k[1], w, len(gl) - w, wr, len(rc) - wr, t("100", 0), t("100", 1), t("200", 0), t("200", 1), t("end", 0),
            t("end", 1), hv100, b100, dict(cond)))
    # openings: first 12 builds (round, kind, tile) of their builders, by cell, most common sequence
    print()
    print("== their opening (first 10 builds over all their builders, by round): most common sequence per cell")
    for k in sorted(cells):
        if cell and k != cell:
            continue
        seqs = Counter()
        ex = {}
        for g in cells[k]:
            bl = sorted((q[0], q[1], q[2], q[3]) for b in g["bb"] for q in b["builds"])[:10]
            s = " ".join("r%d%s(%d,%d)" % (q[0], q[1][:2], q[2], q[3]) for q in bl)
            seqs[s] += 1
            ex.setdefault(s, "%s g%d v%d %s" % (g["mid"][:8], g["g"], g["ver"], "W" if g["res"] == 1.0 else "L"))
        s, c = seqs.most_common(1)[0]
        print("%s %s [%d/%d] %s  (e.g. %s)" % (k[0], k[1], c, len(cells[k]), s, ex[s]))
    if cell:
        return
    print()
    print("== team-wide answers")
    ms_g = sum(1 for g in games if any(q[3] == "mine" for b in g["bb"] for q in b["att"]))
    mine_lost = Counter(l[5] for g in games for l in g["lost"] if l[0] == "mine")
    print("games where their builders hit our mines: %d/%d; our mines lost by killer: %s" % (ms_g, len(games), dict(mine_lost)))
    rk = Counter()
    rk_tile = Counter()
    for g in games:
        for ob in g.get("ob", []):
            if ob.get("kb") and ob.get("path_th"):
                rk[ob["kb"][0]] += 1
    print("our builders that died after entering their half, by killer: %s" % dict(rk))
    ot = Counter()
    life = []
    for g in games:
        for t in g["ot"]:
            if t[5] == "t" and t[0] in ("spike", "sentinel", "gunner", "barrier", "launcher"):
                ot[(t[0], t[7] if t[4] is not None and t[4] < g["n"] - 1 else "alive")] += 1
                if t[0] == "spike":
                    life.append((t[4] if t[4] is not None else g["n"]) - t[1])
    print("our turrets/barriers on their half, fate (kind, killer): %s" % sorted(ot.items(), key=lambda x: -x[1])[:12])
    print("our spikes on their half: n %d, median life %s" % (len(life), med(life)))
    hk = Counter(l[5] for g in games for l in g["lost"] if l[0] == "harvester")
    print("our harvesters lost by killer: %s" % dict(hk))
    att = Counter(q[3] for g in games for b in g["bb"] for q in b["att"])
    print("their builder attacks by target kind: %s" % dict(att))
    hl = Counter(q[3] for g in games for b in g["bb"] for q in b.get("heals", []))
    print("their builder heals by target kind: %s" % dict(hl))


if __name__ == "__main__":
    main()
