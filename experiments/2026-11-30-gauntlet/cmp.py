"""Puppet vs its server game, for one cell: Ti collected and harvester counts of both sides at checkpoints, and how many of
the opponent's scripted builds the puppet placed (same kind and tile), with the delay (local round - scripted round).
  python3 -I cmp.py CELL LOCAL_REPLAY [-v]"""
import gzip
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
cell, loc = sys.argv[1], sys.argv[2]
sc = json.loads(gzip.open(os.path.join(HERE, "puppets", cell + ".json.gz")).read())
us = sc["seat"]
th = sc["team_seat"]
mid, g = sc["src"].split("_g")
srvp = [os.path.join(REP, n) for n in os.listdir(REP) if n.startswith(mid) and n.endswith("_game_%s.replay26" % g)][0]
S = decode.decode(srvp)
L = decode.decode(loc)
print("round   | server Ti us/them  harv us/them | local Ti us/them  harv us/them")
for r in (50, 100, 200, 300, 500, 700, 999):
    row = []
    for D in (S, L):
        R = D["rounds"]
        if r < len(R):
            x = R[r]
            row.append("%6d/%-6d %3d/%-3d" % (x[us]["titanium_collected"], x[th]["titanium_collected"],
                                              x[us]["kinds"].get("harvester", 0), x[th]["kinds"].get("harvester", 0)))
        else:
            row.append("%-21s" % "-")
    print("r%-6d | %s | %s" % (r, row[0], row[1]))
want = [(s[0], s[2], s[3], s[4]) for b in sc["bots"] for s in b["steps"] if s[1] == "build"]
got = {}
for e in L["events"]:
    if e[1] == "place" and e[3] == th:
        got.setdefault((e[4], e[5], e[6]), []).append(e[0])
dl = []
miss = {}
for r, k, x, y in want:
    rs = [q for q in got.get((k, x, y), []) if q >= r - 2]
    if rs:
        dl.append(rs[0] - r)
        got[(k, x, y)].remove(rs[0])
    else:
        miss[k] = miss.get(k, 0) + 1
print("scripted builds %d placed %d (median delay %s, p90 %s); missing by kind %s" % (
    len(want), len(dl), statistics.median(dl) if dl else "-", sorted(dl)[int(0.9 * len(dl))] if dl else "-", miss))
if "-v" in sys.argv:
    for b, bot in enumerate(sc["bots"]):
        bs = [s for s in bot["steps"] if s[1] == "build"]
        print(b, bot["born"], "builds", len(bs), "last step r%d" % bot["steps"][-1][0] if bot["steps"] else "")
    for nm, D in (("server", S), ("local", L)):
        dl = decode.decode(srvp if nm == "server" else loc, with_entities=True)["lifetimes"]
        dl = dl.values() if isinstance(dl, dict) else dl
        print(nm, "builders born-died", " ".join("%s-%s" % (x["born"], x["died"]) for x in sorted(dl, key=lambda x: x["born"])
                                                 if x["team"] == th and x["kind"] == "builder_bot"))
        lost = {}
        for e in D["events"]:
            if e[1] == "remove" and e[3] == th:
                lost[e[4]] = lost.get(e[4], 0) + 1
        print(nm, "removed", lost)
