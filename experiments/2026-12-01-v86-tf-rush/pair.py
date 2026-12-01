"""Paired-seed comparison of two bots from rungames.py lines (same map, seed, opponent, seat).
  python3 -I experiments/2026-12-01-v86-tf-rush/pair.py RES.jsonl BASE NEW"""
import collections
import json
import sys

res, base, new = sys.argv[1], sys.argv[2], sys.argv[3]
G = {}
safe = collections.Counter()
for l in open(res):
    g = json.loads(l)
    safe["games"] += 1
    safe["tracebacks"] += g["tracebacks"] or 0
    safe["tled"] += sum((g["tled"] or {}).values())
    safe["errors"] += sum((g["errors"] or {}).values())
    safe["exit"] += 1 if g["exit"] else 0
    for seat, oth in (("A", "B"), ("B", "A")):
        bot, opp = g[seat], g[oth]
        if bot not in (base, new) or (opp in (base, new) and opp != "v75"):
            continue
        if bot == opp:   # mirror: count from seat A's side only once per bot
            if seat == "B":
                continue
        w = "W" if g["winner"] == seat else "L"
        ti = (g["ti" + seat], g["ti" + oth])
        G[(g["map"], opp, seat if bot != opp else "A", int(g["seed"]), bot)] = (w, g["turns"], ti, g["cond"])
cells = collections.defaultdict(lambda: {base: [], new: []})
diff = []
for (m, o, s, sd, b), v in sorted(G.items()):
    cells[(m, o, s)][b].append(v)
    if b == new and (m, o, s, sd, base) in G:
        vb = G[(m, o, s, sd, base)]
        if vb[0] != v[0]:
            diff.append((m, o, s, sd, vb, v))
print("| map | opp | our seat | %s W/n | %s W/n | %s Ti mean | %s Ti mean |" % (base, new, base, new))
print("|---|---|---|---|---|---|---|")
for k in sorted(cells):
    a, b = cells[k][base], cells[k][new]
    f = lambda L: "%d/%d" % (sum(1 for x in L if x[0] == "W"), len(L))
    t = lambda L: "%d" % (sum(x[2][0] for x in L) / len(L)) if L else "-"
    print("| %s | %s | %s | %s | %s | %s | %s |" % (k + (f(a), f(b), t(a), t(b))))
print("flips (map opp seat seed: base -> new):")
for d in diff:
    print("  ", d)
print("safety:", dict(safe))
