import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collections, json, sys
from lib import *
G = load()
for m in OPEN:
    gs = [g for g in G if g["map"] == m]
    if not gs: continue
    g0 = gs[0]
    cen = [o for o in g0["ores"] if abs(o[3] - o[4]) <= 2]
    print("==", m, "coreA", g0["coreA"], "central ores (x,y,kind,dA,dB):", cen)
    for who in ("Pantheon",):
        rows = []
        for g in gs:
            for t, X, Y, won in sides(g):
                if t != who: continue
                f = g["sides"][X]; o = g["sides"][Y]; opp = g[Y]
                ch = [h for h in f["harv"] if h[3] == "center"]; och = [h for h in o["harv"] if h[3] == "center"]
                eh = [h for h in f["harv"] if h[3] == "enemy"]
                tur = [s for s in f["structs"] if s[1] in ("sentinel", "gunner", "launcher")]
                tur_en = [s for s in f["structs"] if s[4] == "enemy" and s[1] not in ("barrier",)]
                print(" %-13s %s %s %-8s W=%d %s r%-4d B=%2d alive50/100/200=%s/%s/%s zone50-150=%s 150-400=%s cH=%s ocH=%s eH=%s tur=%s enemyZ=%s kills=%s coreDmg=%s ti=%s/%s" % (
                    opp[:13], (g["done"] or "")[5:10], X, g["coreA"] if X == "A" else "", won, g["wc"][:5], g["turns"], f["builders_built"],
                    f["builders_alive"]["50"], f["builders_alive"]["100"], f["builders_alive"]["200"],
                    {k: v for k, v in f["builder_zone"]["50-150"].items() if k != "n"}, {k: v for k, v in f["builder_zone"]["150-400"].items() if k != "n"},
                    [(h[0], h[1], h[2]) for h in ch][:4], [(h[0], h[1], h[2]) for h in och][:4], [(h[0], h[1], h[2]) for h in eh][:3],
                    collections.Counter(s[1] for s in tur), [(s[0], s[1], s[2], s[3]) for s in tur_en][:4], f["kills"], f["enemy_core_first_dmg"],
                    f["ti_col"]["999"], o["ti_col"]["999"]))
