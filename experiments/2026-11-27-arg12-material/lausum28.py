"""C3 line counts of the v28 server games per opponent (from fired28.json, record run rec_pkg3log): `lau known|avoid|forced|refuse|stepoff|noexit|stand_drop` line counts and
games, the forced-path branches. Item 6 supplement. python3 -I experiments/2026-11-27-arg12-material/lausum28.py > experiments/2026-11-27-arg12-material/lausum28_log.txt"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402

res = json.load(open(os.path.join(HERE, "fired28.json")))
print("$ python3 -I experiments/2026-11-27-arg12-material/lausum28.py")
KS = ("lau known", "lau avoid", "lau forced", "lau refuse", "lau stepoff", "lau noexit", "lau stand_drop")
rows = []
for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all ten", L.common.TEN)) + tuple((t, (t,)) for t in L.common.TEN):
    sel = [x for x in res if x["team"] in teams and x["map"] != "oresund"]
    c = collections.Counter()
    g = collections.Counter()
    fb = collections.Counter()
    for x in sel:
        for k in KS:
            c[k] += x["lau"].get(k, 0)
            g[k] += 1 if x["lau"].get(k, 0) else 0
        fb.update(x["lau_forced_br"])
    rows.append((lab, len(sel)) + tuple("%d (%d)" % (c[k], g[k]) for k in KS) + (dict(fb),))
print("lines (games with the line), non-oresund games\n")
print(L.table(("group", "games") + tuple(k.replace("lau ", "") for k in KS) + ("forced by branch",), rows))
