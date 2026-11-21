#!/usr/bin/env python3
"""First round at which v11's game and v10's game on the same (opponent submission, map) block part, side by side for
every opponent: our events (place, remove, attack, heal, build_action, spawn positions) and our builders' positions,
and the opponent's, compared round by round (ids differ between games, so events are compared without ids).
Before any hit on our home v11 = v10 (bots/v11 SHIP with cls INTACT and no enemy spike at the ring = BASE = v10's first
candidate less gate.reserve, which acts only under pressure: experiments/2026-11-21-v11-local identity 80/80), so a
part that starts on the opponent's side is a different draw of the same block, not a switch's doing.
  python3 -I experiments/2026-11-21-v11-server/diverge.py > diverge.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
import rr  # noqa: E402


def sig(D, team, N):
    ev = {}
    for e in D["events"]:
        r = e[0]
        if e[1] in ("place", "remove"):
            t, k, x, y = e[3], e[4], e[5], e[6]
        elif e[1] in ("attack", "heal", "build_action"):
            t, k, x, y = e[3], e[1], e[6], e[7]
        elif e[1] == "fire":
            t, k, x, y = e[2], "fire:" + e[3], e[6], e[7]
        else:
            continue
        if t == team:
            ev.setdefault(r, []).append((e[1], k, x, y))
    pos = {}
    for lf in D["lifetimes"]:
        if lf["team"] != team or lf["kind"] != "builder_bot":
            continue
        for pr, px, py in lf.get("path", []):
            pos.setdefault(pr, []).append((px, py))
    return [(sorted(ev.get(r, [])), sorted(pos.get(r, []))) for r in range(N)]


G = games_v11.games()
ref = {(g["opponent"], g["map"]): g for g in G if g["version"] == 9}
for g in [g for g in G if g["version"] == 10]:
    h = ref.get((g["opponent"], g["map"]))
    if h is None or h["us"] != g["us"]:
        print("%-22s %-9s seats differ or no ref" % (g["opponent"], g["map"]))
        continue
    A = rr.decode.decode(rr.open_game(g), with_entities=True)
    B = rr.decode.decode(rr.open_game(h), with_entities=True)
    N = min(len(A["rounds"]), len(B["rounds"]))
    us = g["us"]
    them = "B" if us == "A" else "A"
    out = []
    for side, t in (("ours", us), ("theirs", them)):
        a, b = sig(A, t, N), sig(B, t, N)
        r = next((i for i in range(N) if a[i] != b[i]), None)
        out.append("%s r%s" % (side, r))
    print("%-22s %-9s seat %s v11 %s r%d / v10 %s r%d | first different round: %s" % (
        g["opponent"], g["map"], us, "W" if g["won"] else "L", len(A["rounds"]) - 1, "W" if h["won"] else "L",
        len(B["rounds"]) - 1, ", ".join(out)))
