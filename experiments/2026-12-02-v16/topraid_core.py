"""Where top raiders put barriers / spikes / mines / sentinels relative to the enemy core (follow-up of topraid.py):
Chebyshev distance to the enemy core block, enemy conveyors orthogonally beside the tile at build time, the piece's life,
enemy builder attacks on it, and for spikes the enemy builders their strikes hit (spawned builders appear on the core's
ring, docs/florent-docs.md 903).
  python3 -I experiments/2026-12-02-v16/topraid_core.py TOPRAID.jsonl REPLAY_DIR [TEAM...]"""
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D  # noqa: E402


def core_cheb(p, c):
    dx = 0 if c[0] <= p[0] <= c[0] + 1 else min(abs(p[0] - c[0]), abs(p[0] - c[0] - 1))
    dy = 0 if c[1] <= p[1] <= c[1] + 1 else min(abs(p[1] - c[1]), abs(p[1] - c[1] - 1))
    return max(dx, dy)


rows = [json.loads(l) for l in open(sys.argv[1])]
rep = sys.argv[2]
teams = set(sys.argv[3:]) or {"Fable Maximus", "Merch Trader", "Pantheon"}
stat = defaultdict(Counter)
life = defaultdict(list)
att = defaultdict(int)
nconv = defaultdict(Counter)
bot_hits = Counter()
games = Counter()
for row in rows:
    if row["team"] not in teams:
        continue
    games[row["team"]] += 1
    p = os.path.join(rep, row["file"])
    d = D.decode(p)
    seat = row["seat"]
    other = "B" if seat == "A" else "A"
    ec = [tuple(c["pos"]) for c in d["header"]["cores"] if c["team"] == other][0]
    ev = d["events"]
    conv = {}
    for e in ev:
        if e[1] == "place" and e[3] == other and e[4] in ("conveyor", "splitter"):
            conv[(e[5], e[6])] = (e[0], e[2])
    gone = {e[2]: e[0] for e in ev if e[1] == "remove"}
    for (r, k, x, y, tag) in row["builds"]:
        if k not in ("barrier", "spike", "mine", "sentinel"):
            continue
        cc = core_cheb((x, y), ec)
        key = (row["team"], k)
        stat[key]["c%d" % min(cc, 6)] += 1
        n = 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = conv.get((x + dx, y + dy))
            if v and v[0] <= r and gone.get(v[1], 10 ** 6) > r:
                n += 1
        nconv[key][n] += 1
        end = d["result"]["turns"]
        for e in ev:
            if e[0] > r and e[1] == "remove" and e[3] == seat and (e[5], e[6]) == (x, y):
                end = e[0]
                break
        life[key].append(end - r)
        att[key] += sum(1 for e in ev if e[1] == "attack" and e[3] == other and (e[6], e[7]) == (x, y) and r < e[0] <= end)
        if k == "spike":
            for e in ev:
                if r < e[0] <= end and e[1] == "damage" and e[3] == other and e[4] == "builder_bot" and \
                        max(abs(e[5] - x), abs(e[6] - y)) == 1:
                    bot_hits[row["team"]] += 1
for key in sorted(stat):
    n = sum(stat[key].values())
    print("%-14s %-8s n=%4d per game %.1f | cheb to enemy core %s | conveyors beside %s | life %.0f | enemy builder "
          "attacks on it %.1f" % (key[0], key[1], n, n / max(1, games[key[0]]), dict(sorted(stat[key].items())),
                                   dict(sorted(nconv[key].items())), sum(life[key]) / n, att[key] / n))
for t in sorted(bot_hits):
    print("%-14s spike hits on enemy builders %d (%.1f per game)" % (t, bot_hits[t], bot_hits[t] / max(1, games[t])))
