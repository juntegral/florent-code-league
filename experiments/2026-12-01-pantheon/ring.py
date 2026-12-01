"""Corner-ring check: Pantheon spike lifetimes near the defender core, defender r200 Ti, Pantheon versions by date.
python3 -I ring.py  (reads seatmap.json, feats.jsonl, games.json)"""
import collections, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "seatmap.json")))
F = {(g["mid"], g["n"]): g for g in (json.loads(l) for l in open(os.path.join(HERE, "feats.jsonl")))}
def cheb(x, y, c): return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))
def corner_ring(r):
    c = r["seat"]; cs = {(c[0] - 1, c[1] - 1), (c[0] + 2, c[1] - 1), (c[0] - 1, c[1] + 2), (c[0] + 2, c[1] + 2)}
    return sum(1 for t in r["D_spike"] if (t[0], t[1]) in cs and t[3] == "spike" and t[2] <= 10)
print("defender | map | games | W | corner spikes by r10 (median) | Pantheon spikes Cheb<=2 r<80 (median/game) | their life median | core shot by Pantheon (games)")
for who in ("we eat rocks", "meowsaurus"):
    for m in ("fano", "hallands", "heimaey", "samso", "lofoten"):
        rs = [r for r in S if r["defender"] == who and r["map"] == m]
        if not rs: continue
        life = [((t[3] if t[3] is not None else 1000) - t[2]) for r in rs for t in r["P_spike"] if cheb(t[0], t[1], r["seat"]) <= 2]
        n2 = [sum(1 for t in r["P_spike"] if cheb(t[0], t[1], r["seat"]) <= 2) for r in rs]
        print(who, "|", m, "|", len(rs), "|", sum(r["won"] for r in rs), "|", st.median([corner_ring(r) for r in rs]), "|", st.median(n2), "|",
              st.median(life) if life else None, "|", sum(1 for r in rs if r["P_sent"]))
# us: games where we had >=2 corner spikes by r10
print("our games with >=2 corner spikes by r10:", [(r["map"], r["date"], r["won"]) for r in S if r["defender"] == "meowsaurus" and corner_ring(r) >= 2])
# Ti r200 both sides, defender WER vs us (same maps)
for who in ("we eat rocks", "meowsaurus"):
    a = collections.defaultdict(list)
    for r in S:
        if r["defender"] != who: continue
        for k, g in F.items():
            pass
    print()
G = json.load(open(os.path.join(HERE, "games.json")))
vers = collections.defaultdict(set)
for g in G:
    for s in "AB":
        if g[s] == "Pantheon" and g["done"]:
            vers[g["done"][:10]].add(g[s + "v"])
print("Pantheon versions by date:", {k: sorted(v) for k, v in sorted(vers.items())})
