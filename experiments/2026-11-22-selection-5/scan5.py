#!/usr/bin/env python3
"""Selection argument 5: per-game counts for the candidates D2-D6 (docs/selection-argument-5.md sections 1, 4, 8).
Read-only. Counts only; nothing here is a verdict. Games:
  band   games_v11.games() without oresund (v11 = server version 10, v10 = 9, v4d = 5; the band set of ops/gauntlets.json)
  top8   the rows of experiments/scout/2026-11-22-ring-reach/reach_games.jsonl (our games that count already opened)
         whose opponent is ranked 1-8 in loop/ladder/20261121T233325Z-ladder.json, without oresund; our version from
         that row (5 = v4d, 10 = v11, anything else = "old")
Every replay passes tools/replay/holdout.py (Holdout.why) and graphfeat.refuse_holdout for BOTH team ids (the opponent's
id alone for a band row that has no ops/features file, as rr.open_game does) before it is decoded; sealed maps are refused by name first. ops/cache/match_info is not read. One worker process.

Definitions (us = our side, them = the other; "line" = our conveyors, harvesters, splitters):
  touch spike   an enemy spike with at least one line building of ours alive on its 8 neighbours at some round of its
                life (R-SPK-01, R-SPK-03)
  d             Chebyshev distance from the spike to our 2x2 core block (R-CORE-01)
  vis           [model] the spike is in our core's vision: min over the 4 footprint tiles of squared distance <= 36
                (doc:897 r2 = 36; core distances are measured from the footprint, R-CORE-02; whether vision is too is
                not probed) -- the only spikes HomeState can name in a duel alert (bots/v12/homestate.py:260, :345, :410)
  in reach      a line building of ours placed on one of the 8 neighbours of an enemy spike alive at that round;
                "died under" = it was removed while that spike still stood
  go            a round where our store's phase goes from PREP (0) to >= 1 (rr.phases; layout v3 only)
  under fire    our core HP fell at some round of the alarm_hold = 20 rounds before the go round
                (bots/v12/config.py:36); hurt = core HP below 500 at the go round
  away hit      our core HP fell in a round where the phase was GO or PLACE (1 or 2)
  no-ammo touch a round in which a touch spike stands and our ammo is below ammo_reserve = 24 (bots/v12/config.py:39)

  python3 -I experiments/2026-11-22-selection-5/scan5.py > experiments/2026-11-22-selection-5/scan5.txt
writes scan5_games.jsonl (one row a game, counts only)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v11-server"))
import games_v11  # noqa: E402
import rr  # noqa: E402

holdout = rr.holdout
G = rr.G
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
# the maps of the verdict-only sets (ops/gauntlets.json band_holdout, top5_holdout): not read here, so that the maps this
# argument chooses on and the maps v13 is judged on stay disjoint (docs/selection-argument-4.md 13.2)
VERDICT_MAPS = {"lofoten", "samso", "inari"}
LINE = ("conveyor", "harvester", "splitter")
BASE = {"conveyor": 3, "harvester": 20, "splitter": 6}     # doc:1701-1703 base costs
AMMO_RESERVE = 24
ALARM_HOLD = 20
CORE_VIS_R2 = 36
LADDER = os.path.join(ROOT, "loop", "ladder", "20261121T233325Z-ladder.json")
REACH = os.path.join(ROOT, "experiments", "scout", "2026-11-22-ring-reach", "reach_games.jsonl")


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def in_vis(x, y, c):
    return min((x - fx) ** 2 + (y - fy) ** 2 for fx in (c[0], c[0] + 1) for fy in (c[1], c[1] + 1)) <= CORE_VIS_R2


def game_list():
    H = holdout.Holdout(ROOT)
    out = []
    seen = set()
    for g in games_v11.games():
        if g["map"] == "oresund":
            continue
        out.append({"gid": g["gid"], "match_id": g["match_id"], "n": g["n"], "map": g["map"], "opp": g["opponent"],
                    "us": g["us"], "won": g["won"], "tag": games_v11.NAME[g["version"]], "pop": "band",
                    "opp_id": g["opp_id"]})
        seen.add(g["gid"])
    top = {t["team_name"]: t["rank"] for t in json.load(open(LADDER))["teams"] if t["rank"] <= 8}
    for line in open(REACH):
        row = json.loads(line)
        if row["opp"] not in top or row["map"] == "oresund":
            continue
        mid, n = row["gid"].rsplit("_", 1)
        tag = {5: "v4d", 10: "v11"}.get(row["version"], "old")
        dup = row["gid"] in seen
        out.append({"gid": row["gid"], "match_id": mid, "n": int(n), "map": row["map"], "opp": row["opp"],
                    "us": row["us"], "won": row["won"], "tag": tag, "pop": "top8", "also_band": dup})
    return H, out


def refuse(H, g):
    if g["map"] in SEALED:
        return "sealed map"
    fp = os.path.join(ROOT, "ops", "features", g["gid"] + ".json")
    path = rr.replay_path(g)
    if os.path.isfile(fp):
        feat = json.load(open(fp))
        tids = [feat["teams"][s]["team_id"] for s in "AB"]
    elif g.get("opp_id"):
        tids = [g["opp_id"]]          # a band row without a feature file: the opponent id of ops/results.jsonl (rr.open_game's check)
    else:
        return "no team ids"
    for tid in tids:
        why = H.why(g["match_id"], g["map"], tid)
        if why:
            return "holdout " + why
        try:
            G.refuse_holdout(path, g["map"], tid)
        except SystemExit as e:
            return str(e)
    if not os.path.isfile(path):
        return "missing replay"
    return None


def one(g):
    path = rr.replay_path(g)
    D = rr.decode.decode(path, with_entities=True)
    us = g["us"]
    them = "B" if us == "A" else "A"
    rows = D["rounds"]
    N = len(rows)
    core = next(tuple(c["pos"]) for c in D["header"]["cores"] if c["team"] == us)
    life = D["lifetimes"]
    end = N
    ours = [lf for lf in life if lf["team"] == us and lf["kind"] in LINE]
    spikes = [lf for lf in life if lf["team"] == them and lf["kind"] == "spike"]

    def alive(lf, r):
        return lf["born"] <= r and (lf["died"] is None or lf["died"] > r)

    touch = []
    for s in spikes:
        s_end = s["died"] if s["died"] is not None else end
        near = [o for o in ours if max(abs(o["x"] - s["x"]), abs(o["y"] - s["y"])) <= 1
                and o["born"] < s_end and (o["died"] is None or o["died"] > s["born"])]
        if not near:
            continue
        t0 = max(s["born"], min(o["born"] for o in near))
        touch.append({"born": s["born"], "died": s["died"], "t0": t0, "d": cheb_block(s["x"], s["y"], core),
                      "vis": in_vis(s["x"], s["y"], core), "x": s["x"], "y": s["y"]})
    # in reach placements
    placed = {"vis": [0, 0, 0], "out": [0, 0, 0]}      # [placed, died under, base Ti of placed]
    first_place = None
    for o in ours:
        b = o["born"]
        for s in spikes:
            if s["born"] < b and (s["died"] is None or s["died"] > b) and \
                    max(abs(o["x"] - s["x"]), abs(o["y"] - s["y"])) <= 1:
                k = "vis" if in_vis(s["x"], s["y"], core) else "out"
                placed[k][0] += 1
                placed[k][1] += 1 if (o["died"] is not None and (s["died"] is None or o["died"] <= s["died"])) else 0
                placed[k][2] += BASE[o["kind"]]
                first_place = b if first_place is None else min(first_place, b)
                break
    # phases
    ph, layout, mode = rr.phases(path, us, core)
    ph = [(p or 0) for p in ph] + [0] * max(0, N - len(ph))
    hp = [rows[r][us]["core_hp"] for r in range(N)]
    ammo = [rows[r][us]["ammo"] for r in range(N)]
    gos = []
    for r in range(1, N):
        if ph[r] >= 1 and ph[r - 1] == 0:
            lo = max(1, r - ALARM_HOLD)
            fell = any(hp[q] < hp[q - 1] for q in range(lo, r + 1))
            gos.append({"r": r, "under_fire": fell, "hurt": hp[r] < 500, "hp": hp[r]})
    fire = next((r for r in range(N) if ph[r] >= 3), None)
    away_hit = sum(1 for r in range(1, N) if ph[r] in (1, 2) and hp[r] < hp[r - 1])
    first_core_hit = next((r for r in range(1, N) if hp[r] < hp[r - 1]), None)
    # no-ammo touch rounds
    na = 0
    na_pre = 0
    first_touch = min((t["t0"] for t in touch), default=None)
    for r in range(N):
        if any(t["t0"] <= r and (t["died"] is None or t["died"] > r) for t in touch):
            if ammo[r] < AMMO_RESERVE:
                na += 1
                if fire is None or r < fire:
                    na_pre += 1
    ammo24 = next((r for r in range(N) if ammo[r] >= AMMO_RESERVE), None)
    volt1 = next((r for r in range(N) if rows[r][us]["voltium_collected"] > 0), None)
    d2 = [s for s in spikes if cheb_block(s["x"], s["y"], core) == 2]
    return {"gid": g["gid"], "pop": g["pop"], "tag": g["tag"], "opp": g["opp"], "map": g["map"], "won": g["won"],
            "also_band": g.get("also_band", False), "rounds": N, "layout": layout,
            "touch": [[t["born"], t["died"], t["d"], int(t["vis"]), t["t0"]] for t in touch],
            "first_touch": first_touch, "placed": placed, "first_place": first_place,
            "gos": gos, "fire": fire, "away_hit": away_hit, "first_core_hit": first_core_hit,
            "na": na, "na_pre": na_pre, "ammo_at_touch": ammo[first_touch] if first_touch is not None else None,
            "ammo24": ammo24, "volt1": volt1,
            "d2_spikes": len(d2), "d2_first": min((s["born"] for s in d2), default=None),
            "conn_cut": None}


def main():
    H, games = game_list()
    print("$ python3 -I experiments/2026-11-22-selection-5/scan5.py")
    out = []
    refused = {}
    for g in games:
        if g["map"] in VERDICT_MAPS:
            refused["verdict-only map (not decoded)"] = refused.get("verdict-only map (not decoded)", 0) + 1
            continue
        why = refuse(H, g)
        if why:
            key = why.split(":")[0][:40]
            refused[key] = refused.get(key, 0) + 1
            continue
        out.append(one(g))
    print("games listed %d, not decoded %d %s, decoded %d" % (len(games), sum(refused.values()), json.dumps(refused, sort_keys=True), len(out)))
    with open(os.path.join(HERE, "scan5_games.jsonl"), "w") as fh:
        for o in out:
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    print("rows written to scan5_games.jsonl; tables: tables5.py")
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
