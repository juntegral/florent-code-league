"""v91: before / after from rungames output, read from our seat (us W/L). A game "map seed A B" where one side is the
arm (or the base, BASE=v75) and the other an opponent (rusht / cutt / v75 mirror) is paired with the same map, seed,
opponent and our seat under the other folder. Prints per (map, opponent, our seat): base wins, arm wins, L->W, W->L,
games equal in winner + rounds + both Ti, our Ti means; then tracebacks / errors / tled over all games.
  python3 -I summ91.py RG.jsonl ARM [BASE=v75]"""
import collections
import json
import sys

rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
ARM = sys.argv[2]
BASE = sys.argv[3] if len(sys.argv) > 3 else "v75"
res = {}
bad = collections.Counter()
for d in rows:
    bad["tracebacks"] += d.get("tracebacks", 0) or 0
    bad["tled"] += sum((d.get("tled") or {}).values())
    bad["errors"] += sum((d.get("errors") or {}).values())
    bad["games"] += 1
    for us, them in (("A", "B"), ("B", "A")):
        me = d[us]
        if me not in (ARM, BASE):
            continue
        opp = d[them]
        if me == BASE and opp == BASE and us == "B":
            continue            # the mirror v75 v75: count it once, as seat A for the base (pairs with arm seat A / B below)
        key = (d["map"], opp, us, d["seed"])
        res[(me,) + key] = (d["winner"] == us, d["turns"], d["ti" + us], d["ti" + them])
cells = collections.defaultdict(lambda: collections.Counter())
for k, v in res.items():
    me, m, opp, us, seed = k
    if me != ARM:
        continue
    bk = (BASE, m, opp, us, seed)
    if opp == ARM:
        continue
    if bk not in res and opp == BASE:
        bk = (BASE, m, BASE, "A", seed)     # mirror: the base mirror is one game per seed
    if bk not in res:
        continue
    b = res[bk]
    c = cells[(m, opp, us)]
    c["n"] += 1
    c["bw"] += b[0]
    c["aw"] += v[0]
    c["lw"] += (not b[0]) and v[0]
    c["wl"] += b[0] and not v[0]
    c["same"] += b == v
    c["bti"] += b[2]
    c["ati"] += v[2]
print("| 지도 | 상대 | 우리 자리 | n | 전(%s) 승 | 후(%s) 승 | L→W | W→L | 판까지 같음 | 우리 Ti 평균 전 → 후 |" % (BASE, ARM))
print("|---|---|---|---|---|---|---|---|---|---|")
for (m, opp, us), c in sorted(cells.items()):
    n = c["n"]
    print("| %s | %s | %s | %d | %d | %d | %d | %d | %d | %d → %d |" % (m, opp, us, n, c["bw"], c["aw"], c["lw"], c["wl"], c["same"],
                                                               c["bti"] // n, c["ati"] // n))
print("games %(games)d, tracebacks %(tracebacks)d, errors %(errors)d, tled %(tled)d" % bad)
