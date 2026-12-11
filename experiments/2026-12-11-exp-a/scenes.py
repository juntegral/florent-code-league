#!/usr/bin/env python3
"""Pre-registered server scenes (exp A). Reads the downloaded server replays of our core_destroyed losses, keeps the
games where enemy SENTINELS shot our core, and writes the scene list (no replay content beyond these numbers).

  python3 -I experiments/2026-12-11-exp-a/scenes.py GAMES.json REPDIR OUT.json

Rule (written before any fix, see PREREG.md):
  - game: a server game of our v161 that we lost by core_destroyed to gg wp / Clankers / Merch Trader / Pantheon / TF
    (matches listed 2026-12-10 03:36 .. 2026-12-11 12:36 UTC), duplicates (same opponent, map, seat, turns, turret
    counts) dropped;
  - scene: enemy sentinel shots that hit our core footprint >= 10 and they are >= 50 % of all enemy shots at our core;
  - branch round R = (round the first core-shooting enemy sentinel was placed) - 20, at least 1;
  - horizon end E = server death round + 150 (capped by 2000 = game length).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

LEAD = 20
EXTRA = 150


def scene(path, seat):
    D = decode.decode(path, True)
    us = seat
    core = [c for c in D["header"]["cores"] if c["team"] == us][0]
    cx, cy = core["pos"]
    foot = {(cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    sent_shots, all_shots, sent_place = [], 0, {}
    for ev in D["events"]:
        if ev[1] == "place" and ev[4] == "sentinel" and ev[3] != us:
            sent_place.setdefault((ev[5], ev[6]), ev[0])
        if ev[1] == "fire" and ev[2] != us and (ev[6], ev[7]) in foot:
            all_shots += 1
            if ev[3] == "sentinel":
                sent_shots.append((ev[0], ev[4], ev[5]))
    res = D["result"]
    out = {"core": [cx, cy], "sent_core_shots": len(sent_shots), "all_core_shots": all_shots,
           "turns": res["turns"], "winner": res["winner"], "cond": res["win_condition"],
           "game_mode": D["header"].get("game_mode")}
    if not sent_shots:
        return out
    first = min(s[0] for s in sent_shots)
    shooters = {(s[1], s[2]) for s in sent_shots}
    placed = [sent_place[p] for p in shooters if p in sent_place]
    p0 = min(placed) if placed else first
    out.update({"first_sent_shot": first, "first_shooter_placed": p0, "shooters": len(shooters),
                "R": max(1, min(p0, first) - LEAD), "E": min(2000, res["turns"] + EXTRA)})
    return out


def main():
    games = json.load(open(sys.argv[1]))
    rep = sys.argv[2]
    rows = []
    for g in games:
        if g["dup"]:
            continue
        p = os.path.join(rep, "%s_%d.replay26" % (g["match"][:8], g["game"]))
        s = scene(p, g["seat"])
        s.update({k: g[k] for k in ("opp", "match", "game", "map", "seat", "seed")})
        s["keep"] = s["sent_core_shots"] >= 10 and s["sent_core_shots"] >= 0.5 * max(1, s["all_core_shots"]) \
            and s["cond"] == "core_destroyed" and s["winner"] != g["seat"]
        rows.append(s)
    json.dump(rows, open(sys.argv[3], "w"), indent=1)
    for s in rows:
        print("%-12s %-9s %s %s %4d sent%4d/%4d R=%s E=%s keep=%s" % (s["opp"], s["map"], s["seat"], s["match"][:8],
              s["turns"], s["sent_core_shots"], s["all_core_shots"], s.get("R"), s.get("E"), s["keep"]))
    print("kept", sum(s["keep"] for s in rows), "of", len(rows))


if __name__ == "__main__":
    main()
