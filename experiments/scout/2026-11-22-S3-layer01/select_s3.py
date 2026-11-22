#!/usr/bin/env python3
"""Layer-2 game selection for S3 (docs/scout-method.md section 2), applied by code before any game is read in depth.
Reads ti_games.jsonl (ti_table.py), the pool (scene_table.pool(), refusals applied to both teams) and the earlier
selection (experiments/scout/2026-11-22-layer01/selection.json). Opens no replay. Rules and tie-breaks were fixed in this
header before the script was run; the tables of ti_table.txt (counts only) were seen, no game was read.

S3: "in games decided on titanium (win condition titanium_collected), what separates the winner from the loser, and
when is it decided?"

Main set (4 games) and reserves (4 games): top-8 teams, games without us
  M1 team: ladder snapshot loop/ladder/20261121T233325Z-ladder.json ranks 1-8, in rank (rating) order.
  M2 game: top8_top8 group of ti_table.py (both teams ranks 1-8, so the opponent is strong: top half), win condition
     titanium_collected, decoded (not refused for either team).
  M3 version stable: the team's version in that game has >= 3 games on disk (every ops/features file, the rule of
     experiments/scout/2026-11-22-layer01/select.py R3).
  M4 scene: every M2 game has it (a titanium decision between strong teams). The won game is a titanium_collected win of
     the team, the lost game a titanium_collected loss.
  M5 not oresund. Reason (fixed before reading): on oresund the seats rebuild a harvester about every round (>= 700
     harvester builds; ti_table.txt "seats with >= 700 harvester builds": top8_top8 oresund 7 of 8 seats) and the margin
     is 20 Ti (ti_table.txt (b) "oresund winner seats"); it is 4 of the 109 top-8 games, a different question
     (the harvester pump, R-CLM-05), and our bot already pumps (bots/v11/config.py:43).
  M6 not read before: no game of experiments/scout/2026-11-22-layer01/selection.json (S1 and S2, main and reserves).
  M7 one won + one lost game per team; the four main games (two teams) on four different maps.
  Tie-breaks inside a team (fixed here):
     T1 same version for the won and the lost game when possible;
     T2 stronger opponents first (sum of the two opponents' ranks, lower first);
     T3 later completed_at first (summed as the later of the two, i.e. the pair whose older game is newer);
     T4 gid order.
  A team with no pair that satisfies M2-M7 given the maps already taken is skipped; the next team is tried.
  Reserves: the same procedure continued over the teams not chosen for the main set (in rank order) for two more pairs.
     Maps: the four reserve games on four different maps; maps of the main four avoided where a pair exists without
     them, otherwise allowed and flagged ("overlap"). (Six non-oresund maps exist in the top8_top8 titanium games, so
     eight games on distinct maps are impossible: ti_table.txt "decoded games per group and map".)

Comparison set (4 games): our games against the top 8
  C1 our seat, opponent ranks 1-8 (ti_table.py us_top8), titanium_collected, decoded.
  C2 two titanium wins and two titanium losses, our version v4d (server version 5) or v11 (server version 10).
  C3 the four games on four different maps.
  C4 tie-breaks: one v4d and one v11 game in each pair when possible; stronger opponent (lower rank) first; later
     completed_at first; gid.
  Fallback (fixed here, applied in this order only where C2-C3 cannot be met; each use is flagged in the output):
     F1 a win slot that has no v4d/v11 candidate on a free map is filled from any of our versions with >= 3 games on disk
        (same M3 rule), not-oresund first;
     F2 if still empty, a v4d/v11 game on an already used map is allowed (flag "overlap").
     Oresund is not excluded for our games (our titanium wins against the top 8 are there; ti_table.txt (a1)), but a
     not-oresund game is taken first for every slot (the main set has no oresund game).
Usage: python3 -I experiments/scout/2026-11-22-S3-layer01/select_s3.py > .../selection.txt   (writes selection.json)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ti_table as T  # noqa: E402

ST = T.ST
PREV = os.path.join(ST.HERE, "selection.json")
SPLIT = T.SPLIT


def gids_in(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "gid" and isinstance(v, str):
                out.add(v)
            else:
                gids_in(v, out)
    elif isinstance(x, list):
        for v in x:
            gids_in(v, out)
    return out


def row(e, role, flag=""):
    return {"role": role, "gid": e["gid"], "match_id": e["gid"].rsplit("_", 1)[0], "game": int(e["gid"].rsplit("_", 1)[1]),
            "map": e["map"], "team": e["team"], "rank": e["rank"], "version": e["version"], "side": e["side"],
            "opponent": e["opp"], "opponent_rank": e["opp_rank"], "result": "won" if e["won"] else "lost",
            "decided": e["decided"], "margin": e["me"]["tc"]["1000"] - e["op"]["tc"]["1000"],
            "completed_at": e["completed_at"], "flag": flag}


def best_pair(es, taken_maps, avoid_maps):
    """es: one team's eligible entries. Returns (won, lost, flag) or None."""
    W = [e for e in es if e["won"]]
    L = [e for e in es if not e["won"]]
    cands = []
    for w in W:
        for lo in L:
            if w["map"] == lo["map"] or w["map"] in taken_maps or lo["map"] in taken_maps:
                continue
            ov = int(w["map"] in avoid_maps) + int(lo["map"] in avoid_maps)
            key = (ov, 0 if w["version"] == lo["version"] else 1, w["opp_rank"] + lo["opp_rank"],
                   "".join(chr(255 - ord(c)) for c in min(w["completed_at"] or "", lo["completed_at"] or "")), w["gid"], lo["gid"])
            cands.append((key, w, lo))
    if not cands:
        return None
    k, w, lo = min(cands, key=lambda c: c[0])
    return w, lo, ("overlap with main maps" if k[0] else "")


def main():
    L = ST.ladder()
    rank = {k: v[0] for k, v in L.items()}
    games = ST.pool()
    for g in games:
        g["grp"] = T.group(g, rank)
    vcount = {}
    for g in games:
        for s in "AB":
            k = (g["teams"][s]["team_name"], g["teams"][s]["version"])
            vcount[k] = vcount.get(k, 0) + 1
    res = {}
    for line in open(T.OUT):
        x = json.loads(line)
        res[x["gid"]] = x
    todo = [g for g in games if g["grp"] and not g["refused"] and g["win_condition"] == "titanium_collected"]
    E = T.entries(todo, res, rank)
    prev = gids_in(json.load(open(PREV)), set())
    print("excluded (read before in S1/S2 selection.json): %d game ids" % len(prev))
    out = {"main": [], "reserve": [], "comparison": []}
    # ---------------- main and reserves
    t8 = [e for e in E if e["grp"] == "top8_top8" and e["map"] != SPLIT and e["gid"] not in prev
          and vcount[(e["team"], e["version"])] >= 3]
    top8 = sorted(v for v in L.values() if v[0] <= 8)
    print("eligible top8_top8 entries (team seat, not oresund, not read before, stable version): %d" % len(t8))
    for rk, nm, rt in top8:
        es = [e for e in t8 if e["team"] == nm]
        print("  %d %-16s won %3d lost %3d  versions %s" % (rk, nm, sum(e["won"] for e in es), sum(not e["won"] for e in es),
                                                          sorted(set(e["version"] for e in es))))
    chosen = []
    taken = set()
    for rk, nm, rt in top8:
        if len(chosen) == 2:
            break
        p = best_pair([e for e in t8 if e["team"] == nm], taken, set())
        if p:
            chosen.append(nm)
            for e in p[:2]:
                out["main"].append(row(e, "main"))
                taken.add(e["map"])
        else:
            print("  main: %s skipped (no pair on free maps)" % nm)
    main_maps = set(taken)
    rtaken = set()
    used_teams = set(chosen)
    for rk, nm, rt in top8:
        if len(out["reserve"]) == 4:
            break
        if nm in used_teams:
            continue
        p = best_pair([e for e in t8 if e["team"] == nm and e["gid"] not in set(x["gid"] for x in out["main"])], rtaken, main_maps)
        if p:
            used_teams.add(nm)
            for e in p[:2]:
                out["reserve"].append(row(e, "reserve", p[2]))
                rtaken.add(e["map"])
        else:
            print("  reserve: %s skipped (no pair on free maps)" % nm)
    # ---------------- comparison: our games vs the top 8
    us = [e for e in E if e["grp"] == "us_top8"]
    vok = lambda e: e["version"] in (5, 10)  # noqa: E731
    stable = lambda e: vcount[(ST.US, e["version"])] >= 3  # noqa: E731
    cmaps = set()
    comp = []

    def key(e, prefer_version):
        return (1 if e["map"] == SPLIT else 0, 0 if e["version"] == prefer_version else 1, e["opp_rank"],
                "".join(chr(255 - ord(c)) for c in (e["completed_at"] or "")), e["gid"])
    for won in (True, False):
        for prefer in (5, 10):
            pool_ = [e for e in us if e["won"] == won and e["gid"] not in set(c["gid"] for c in comp)]
            c1 = [e for e in pool_ if vok(e) and e["map"] not in cmaps]
            flag = ""
            if not c1:
                c1 = [e for e in pool_ if stable(e) and e["map"] not in cmaps]
                if c1:
                    flag = "F1: version %d (not v4d/v11)" % min(c1, key=lambda e: key(e, prefer))["version"]
            if not c1:
                c1, flag = [e for e in pool_ if vok(e)], "F2: overlap"
            if not c1:
                print("  comparison: no candidate for %s slot" % ("won" if won else "lost"))
                continue
            e = min(c1, key=lambda e: key(e, prefer))
            comp.append(e)
            cmaps.add(e["map"])
            if e["map"] == SPLIT:
                flag = (flag + "; " if flag else "") + "oresund (harvester pump map)"
            out["comparison"].append(row(e, "comparison", flag))
    print()
    for part in ("main", "reserve", "comparison"):
        print("== %s" % part)
        for x in out[part]:
            print("  %-36s %-9s %-16s r%d v%-4s vs %-20s r%-2d %-4s decided r%-4s margin %6d  %s %s" % (
                x["gid"], x["map"], x["team"], x["rank"], x["version"], x["opponent"], x["opponent_rank"], x["result"],
                x["decided"], x["margin"], (x["completed_at"] or "")[:16], x["flag"]))
    json.dump(out, open(os.path.join(HERE, "selection.json"), "w"), indent=1, sort_keys=True)
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
