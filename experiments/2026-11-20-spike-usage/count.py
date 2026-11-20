"""Turrets built per game by team, from the cached `fcode match info --json` outputs (turretsA/B = built totals,
experiments/2026-11-19-baseline-top5/results.md). Usage: python3 -I experiments/2026-11-20-spike-usage/count.py"""
import collections, glob, json
per = collections.defaultdict(collections.Counter); games = collections.Counter()
for f in glob.glob("ops/cache/match_info/*.json"):
    d = json.load(open(f)); m = d["match"]
    for g in d["games"]:
        for s in "AB":
            name = m["team%sName" % s]
            key = name if name != "meowsaurus" else "meowsaurus v%s" % m.get("team%sVersion" % s)
            games[key] += 1
            for k, n in (g.get("turrets" + s) or {}).items():
                per[key][k] += n
for n in ["we eat rocks", "Merch Trader", "Cookie SE", "AlphaDuck", "O(1)", "meowsaurus v1", "meowsaurus v3"]:
    c = per[n]; t = sum(c.values()) or 1
    print("%-14s games=%3d  built per game: %s  spike share %.0f%%" % (n, games[n], {k: round(v / games[n], 1) for k, v in sorted(c.items())}, 100.0 * c["spike"] / t))
