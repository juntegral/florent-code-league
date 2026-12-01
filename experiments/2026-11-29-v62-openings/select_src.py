#!/usr/bin/env python3
"""Pick, per map and seat, the best replay of the map's strongest top team (v62 openings, docs/build-v62-openings-2026-11-29.md).
Candidates: decoded sides of both studies (held-out games already skipped there), a won game, replay file present.
Rank: connected Ti at r100, then r50, then Ti collected at r100.  Prints jobs: MAP SEAT REPLAY TEAM ...
  python3 -I select_src.py > jobs.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/top7/replays"
BEST = {"senja": "Pantheon", "fano": "Clankers", "dovre": "Fable Maximus", "hallands": "Pantheon", "tjorn": "Clankers",
        "heimaey": "Fable Maximus", "sognefjord": "Merch Trader", "aland": "Pantheon", "andoya": "Pantheon",
        "lofoten": "Clankers", "samso": "Erebus"}
rows = []
for f in ("2026-11-29-map-plans/sides_new.jsonl", "2026-11-29-top7-study/sides.jsonl"):
    rows += [json.loads(l) for l in open(os.path.join(EXP, f))]
for m, team in BEST.items():
    for seat in "AB":
        c = []
        for r in rows:
            if r["map"] != m or r["team"] != team or r["seat"] != seat or not r["won"]:
                continue
            mid, g = r["gid"].rsplit("_", 1)
            p = os.path.join(SCR, "%s_game_%s.replay26" % (mid, g))
            if not os.path.isfile(p):
                continue
            fl = r.get("flow", {})
            k = (fl.get("100", {}).get("conn_ti", 0), fl.get("50", {}).get("conn_ti", 0), r["ti_coll_at"].get("100", 0))
            c.append((k, p, r))
        c.sort(key=lambda t: t[0], reverse=True)
        if not c:
            print("# none", m, seat, team)
            continue
        k, p, r = c[0]
        print(m, seat, p, team.replace(" ", "_"), "conn100/50/ti100", k[0], k[1], k[2], "n_cand", len(c))
