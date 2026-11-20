#!/usr/bin/env python3
"""plan.md 근거: 네 팀 폴더의 games.json(해부에 쓴 v4d 판 목록)에서 팀별·맵별 승패를 센다. 묶음은 볼티움까지의 사슬 길이
(plan_volt_dist.py): 먼 맵 = dovre, hallands, lofoten(20칸 이상), 가까운 맵 = 그 밖의 전투 맵, 경제 맵 = oresund, inari.
Usage: python3 -I experiments/2026-11-20-band-anatomy/plan_counts.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FAR = {"dovre", "hallands", "lofoten"}
ECO = {"oresund", "inari"}
tot = {}
for team in ("pantheon", "the-flotte-experience", "lorem-ipsum", "big-o"):
    g = json.load(open(os.path.join(HERE, team, "games.json"), encoding="utf-8"))
    if isinstance(g, dict):
        g = g["games"]
    for x in g:
        won = bool(x.get("we_won", x.get("won")))
        m = x["map"]
        grp = "eco" if m in ECO else ("far_volt" if m in FAR else "near_volt")
        for key in (("team", team), ("map", m), ("group", grp), ("src", x["src"]), ("src_group", x["src"] + ":" + grp),
                    ("band_map", m) if x["src"] == "band" else ("ladder_map", m), ("all", "all"),
                    ("wc_loss", x["win_condition"]) if not won else ("wc_win", x["win_condition"]),
                    ("band_wc_loss", x["win_condition"]) if (not won and x["src"] == "band") else ("skip", "")):
            w, n = tot.get(key, (0, 0))
            tot[key] = (w + won, n + 1)
for key in sorted(tot):
    if key[0] == "skip":
        continue
    w, n = tot[key]
    print("%-12s %-24s wins %2d / %2d" % (key[0], key[1], w, n))
