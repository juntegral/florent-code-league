#!/usr/bin/env python3
"""Layer-2 game selection for S1 and S2 (docs/scout-method.md section 2), applied by code before any game is read.
Reads scene_games.jsonl (scene_table.py) and the pool; opens no replay.

Rule (as applied; written and committed before anyone reads the chosen games)
  R1 team: ladder snapshot loop/ladder/20261121T233325Z-ladder.json ranks 1-8, taken in rank (rating) order.
  R2 game: without us, opponent of the top half (ranks 1-25 of the snapshot), not refused (scene_table.pool()).
  R3 version stable: the team's version in that game has >= 3 games on disk (stability.py, "all").
  R4 scene present: S1 = the team's seat has a HOME_CUT (scene_table.py definition) in the window of our own losing
     cuts: cut round <= W, W = the nearest-rank 90th percentile of the first-cut rounds of our weak-four losses
     (experiments/2026-11-20-replay-reading/detect.jsonl, the 90 losses with a cut; computed below). The S1 problem
     is the early cut (our cut before stock60 won 8 of 81, experiments/2026-11-20-replay-reading/record.json); a cut of
     one harvester out of six at round 600 is not it. (A first try used "before the team's stock60"; stock60 =
     ammo//2 + voltium >= 60 is our bot's gate, and teams that turn voltium into ammo and fire never reach it, so it let
     a round-601 cut through. Replaced before any game was read.) S2 = every R2 game has the scene
     (a result between strong teams); the won game must end with the team's most frequent win condition among its R2-R3
     wins, the lost game with the most frequent win condition among its R2-R3 losses.
  R5 one won + one lost game per team; the four games of a question (two teams) on four different maps.
  Tie-breaks inside a team (fixed here, before reading):
     T1 same version for the won and the lost game when possible (the pair then shows one bot under two outcomes);
     T2 S1 won game: recovered within 20 rounds first (the case S1 (나) asks about); S1 lost game: not recovered first;
     T3 stronger opponent first (lower opponent rank), summed over the pair;
     T4 later completed_at first (closer to the version the team runs now); T5 gid.
  A team with no pair that satisfies R2-R5 given the maps already taken is skipped; the next team is tried.
  R6 the two questions do not share a game: S2 is chosen after S1 and skips every S1 game (main and reserve), so each
     game is read for one question only.
  Reserves: the same procedure continued over the remaining teams for two more pairs, on maps not used by the main four
  and not by each other; if no such pair exists, overlap with the main maps is allowed and flagged.
Usage: python3 -I experiments/scout/2026-11-22-layer01/select.py   (prints; writes selection.json)"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_table as S  # noqa: E402


def modal(xs):
    d = {}
    for x in xs:
        d[x] = d.get(x, 0) + 1
    return max(sorted(d), key=lambda k: d[k]) if d else None


def main():
    L = S.ladder()
    games = S.pool()
    res = {}
    for line in open(S.OUT):
        x = json.loads(line)
        res[x["gid"]] = x
    vcount = {}
    for g in games:
        for s in "AB":
            k = (g["teams"][s]["team_name"], g["teams"][s]["version"])
            vcount[k] = vcount.get(k, 0) + 1
    ent = [e for (lab, e) in S.entries(games, res, L) if lab != S.US and not lab.startswith(S.US)]
    for e in ent:
        e["team"] = None
    gmap = {g["gid"]: g for g in games}
    for e in ent:
        e["team"] = gmap[e["gid"]]["teams"][e["side"]]["team_name"]
    top8 = sorted(v for v in L.values() if v[0] <= S.TOP8)
    W_, n_ = S.early_window()
    print("S1 window W = %d (nearest-rank p90 of %d first-cut rounds of our weak-four losses)" % (W_, n_))
    out = {"S1_window": W_}
    taken = set()
    for q in ("S1", "S2"):
        print("== %s" % q)
        cands = {}
        for rk, nm, rt in top8:
            es = [e for e in ent if e["team"] == nm and vcount[(nm, e["version"])] >= 3]
            if q == "S1":
                es = [e for e in es if e["cut"] and e["cut"]["r"] <= W_]
                W = [e for e in es if e["won"]]
                Lo = [e for e in es if not e["won"]]
                wc = (None, None)
            else:
                es = [e for e in es if e["gid"] not in taken]
                wcw = modal([e["win_condition"] for e in es if e["won"]])
                wcl = modal([e["win_condition"] for e in es if not e["won"]])
                W = [e for e in es if e["won"] and e["win_condition"] == wcw]
                Lo = [e for e in es if not e["won"] and e["win_condition"] == wcl]
                wc = (wcw, wcl)
            pairs = []
            for w, lo in itertools.product(W, Lo):
                if w["map"] == lo["map"]:
                    continue
                key = (0 if w["version"] == lo["version"] else 1,
                       (0 if w["cut"]["rec20"] else 1) + (0 if not lo["cut"]["rec20"] else 1) if q == "S1" else 0,
                       w["opp_rank"] + lo["opp_rank"],
                       "".join(chr(255 - ord(c)) for c in max(w["completed_at"] or "", lo["completed_at"] or "")),
                       w["gid"], lo["gid"])
                pairs.append((key, w, lo))
            pairs.sort(key=lambda p: p[0])
            cands[nm] = pairs
            print("  %d %-14s stable-version scene games: won %d, lost %d; pairs %d%s" % (
                rk, nm, len(W), len(Lo), len(pairs), ("; S2 conditions won=%s lost=%s" % wc) if q == "S2" else ""))

        def pick(teams, used, n_pairs, allow_overlap_with=()):
            chosen = []
            for rk, nm, rt in teams:
                if len(chosen) >= n_pairs:
                    break
                for key, w, lo in cands[nm]:
                    if w["map"] in used or lo["map"] in used:
                        continue
                    chosen.append((nm, rk, w, lo, key))
                    used |= {w["map"], lo["map"]}
                    break
            return chosen
        used = set()
        main_ = pick(top8, used, 2)
        main_teams = {c[0] for c in main_}
        rest = [t for t in top8 if t[1] not in main_teams]
        used_r = set(used)
        res_ = pick(rest, used_r, 2)
        flag = False
        if len(res_) < 2:
            used_r2 = set(m for c in res_ for m in (c[2]["map"], c[3]["map"]))
            more = pick([t for t in rest if t[1] not in {c[0] for c in res_}], used_r2, 2 - len(res_))
            if more:
                flag = True
            res_ += more

        def show(tag, cs):
            rows = []
            for nm, rk, w, lo, key in cs:
                for lab, e in (("won", w), ("lost", lo)):
                    c = e["cut"]
                    print("  %-7s %d %-14s %-4s v%-4s %s game %d  map %-9s vs %-24s (rank %2d) %s rounds %d%s" % (
                        tag, rk, nm, lab, e["version"], e["match_id"], e["n"], e["map"], e["opp"], e["opp_rank"],
                        e["win_condition"], e["rounds"],
                        (" | HOME_CUT r%d d_core %d by %s conn %d->%d rec20 %s rec50 %s" % (
                            c["r"], c["d_core"], "+".join(c["means"]) or "?", c["conn_before"], c["conn_after"], c["rec20"], c["rec50"])) if c else ""))
                    rows.append({"role": tag, "team": nm, "rank": rk, "result": lab, "version": e["version"], "match_id": e["match_id"],
                                 "game": e["n"], "gid": e["gid"], "map": e["map"], "opponent": e["opp"], "opponent_rank": e["opp_rank"],
                                 "win_condition": e["win_condition"], "rounds": e["rounds"], "side": e["side"], "cut": c})
            return rows
        print("  proposed:")
        a = show("main", main_)
        print("  reserve%s:" % (" (overlaps main maps where no other pair existed)" if flag else ""))
        b = show("reserve", res_)
        out[q] = {"main": a, "reserve": b, "reserve_overlaps_main_maps": flag}
        taken |= {x["gid"] for x in a + b}
        print()
    with open(os.path.join(HERE, "selection.json"), "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
