"""Main-session recount of v29 verdict numbers from experiments/2026-11-27-arg13-material (game13_rows.json, cf13_rows.json).
python3 -I experiments/2026-11-27-arg13-verdict/recount.py > experiments/2026-11-27-arg13-verdict/recount_log.txt"""
import json, collections
g = json.load(open("experiments/2026-11-27-arg13-material/game13_rows.json"))
c = json.load(open("experiments/2026-11-27-arg13-material/cf13_rows.json"))
print("game rows", len(g), "keys", sorted(g[0].keys())[:40])
print("cf rows", len(c), "keys", sorted(c[0].keys())[:40])
non = [r for r in g if r["map"] != "oresund"]
m1 = sum(len(r.get("m1") or []) if isinstance(r.get("m1"), list) else int(r.get("m1") or 0) for r in g)
mines = sum(len(r.get("k1_mines") or []) if isinstance(r.get("k1_mines"), list) else int(r.get("k1_mines") or 0) for r in g)
print("K1 m1 wrong fires", m1, "of mines", mines, "| games with a mine <= r150 (non-oresund)", sum(1 for r in non if r.get("k1_mine150")), "/", len(non))
k2 = [r for r in c if r.get("k2")]
print("k2 keys", sorted(k2[0]["k2"].keys()) if k2 else None)
lab = collections.Counter()
for r in k2:
    s = r["k2"]
    lab[(r["opp"], s.get("result") or s.get("verdict") or s.get("kind"))] += 1
print(dict(lab))
