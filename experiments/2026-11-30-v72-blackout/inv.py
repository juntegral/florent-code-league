"""Inventory: our server games (v>=46) vs Clankers / Coreflood per map, seat, result; top-7 games with Clankers vs Merch.
  python3 -I inv.py"""
import collections, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
c = collections.Counter()
for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
    r = json.loads(l)
    if (r.get("version") or 0) >= 46 and r["opp"][:5] in ("Clank", "Coref"):
        c[(r["map"], r["opp"][:5], r["seat"], "W" if r["result"] else "L")] += 1
for k, v in sorted(c.items()):
    print(*k, v)
t = collections.Counter()
for l in open(ROOT + "/experiments/2026-11-29-map-plans/games_index.jsonl"):
    r = json.loads(l)
    n = {r["A"]["name"][:5]: "A", r["B"]["name"][:5]: "B"}
    if "Clank" in n:
        o = [k for k in n if k != "Clank"][0]
        w = r["winner_side"] == n["Clank"]
        t[(o, r["map"], "Cl" + n["Clank"], "ClW" if w else "ClL")] += 1
for k, v in sorted(t.items()):
    print("top", *k, v)
