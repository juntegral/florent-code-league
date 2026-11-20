#!/usr/bin/env python3
"""Enemy sentinels / gunners placed within Chebyshev 6 of our core block, per game: [round, kind, x, y, cheb].
Also the round our core hp first fell below 250 (decode rounds core_hp). Counts only."""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode  # noqa: E402
G = json.load(open("games.json"))
for g in G:
    us = g["seat"]; them = "B" if us == "A" else "A"
    d = decode.decode(g["replay"]); c = next(x["pos"] for x in d["header"]["cores"] if x["team"] == us)
    ch = lambda x, y: max(max(c[0]-x, 0, x-(c[0]+1)), max(c[1]-y, 0, y-(c[1]+1)))
    near = [[e[0], e[4], e[5], e[6], ch(e[5], e[6])] for e in d["events"] if e[1] == "place" and e[3] == them and e[4] in ("sentinel", "gunner") and ch(e[5], e[6]) <= 6]
    hp = [(row["r"], row[us].get("core_hp")) for row in d["rounds"]]
    below = next((r for r, h in hp if h is not None and h < 250), None)
    print(f"{g['match_id'][:8]}_{g['game']} {g['map']} {'WIN' if g['we_won'] else 'loss'} {g['win_condition']} r{g['rounds']}: core<250 at r{below}; enemy sentinel/gunner within cheb 6 of our core: {near}")
