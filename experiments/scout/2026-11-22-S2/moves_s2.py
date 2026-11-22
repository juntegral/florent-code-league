#!/usr/bin/env python3
"""Round-by-round event list of one of the four S2 games (read_s2.py GAMES), for reading a window by eye.
Read-only (tools/replay/decode.py); the holdout refusal of tools/replay/render.py runs first.

Usage: python3 -I experiments/scout/2026-11-22-S2/moves_s2.py G1 --from 0 --to 40 [--team WER|MT] [--kinds place,remove,...]
         [--no-belts]
Rows: r, team, event. place/remove: kind and tile with d_own/d_enemy (Chebyshev to the own / enemy core block);
attack/heal/build: builder id (last 4 digits), its tile, target tile and what stood there; fire: turret kind, from -> to;
mine: mine tile, victim; damage summed per entity per round (kind, tile, delta, hp after); move lines are left out
(builder positions are shown in the attack/build rows)."""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read_s2 as RS  # noqa: E402

decode = RS.decode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game", choices=sorted(RS.GAMES))
    ap.add_argument("--from", dest="lo", type=int, default=0)
    ap.add_argument("--to", dest="hi", type=int, default=50)
    ap.add_argument("--team")
    ap.add_argument("--kinds")
    ap.add_argument("--no-belts", action="store_true")
    a = ap.parse_args()
    mid, n, mp_ = RS.GAMES[a.game]
    path = os.path.join(RS.REPLAYS, "%s_game_%d.replay26" % (mid, n))
    RS.render._refuse_holdout(path)
    nm = RS.names(mid)
    D = decode.decode(path, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    kinds = set(a.kinds.split(",")) if a.kinds else None
    want = None
    if a.team:
        want = [t for t in "AB" if nm[t] == a.team]
    # what stands on each tile (last placement before the round)
    stand = {}
    order = sorted(D["events"], key=lambda e: e[0])

    def dd(p, t):
        return "%d/%d" % (RS.cheb_block(p, cores[t]), RS.cheb_block(p, cores[RS.other(t)]))
    dmg_acc = {}
    print("%s %s game %d %s  A=%s core %s  B=%s core %s  (d = own/enemy Chebyshev)" % (
        a.game, mid[:8], n, mp_, nm["A"], cores["A"], nm["B"], cores["B"]))
    for e in order:
        r, k = e[0], e[1]
        if k == "place":
            stand[(e[5], e[6])] = (e[3], e[4])
        if r < a.lo or r > a.hi:
            if k == "remove":
                stand.pop((e[5], e[6]), None)
            continue
        if kinds and k not in kinds:
            if k == "remove":
                stand.pop((e[5], e[6]), None)
            continue
        if k == "place":
            t = e[3]
            if (want and t not in want) or (a.no_belts and e[4] == "conveyor"):
                continue
            print("r%4d %-3s place  %-11s (%2d,%2d) d %s" % (r, nm[t], e[4], e[5], e[6], dd((e[5], e[6]), t)))
        elif k == "remove":
            t = e[3]
            stand.pop((e[5], e[6]), None)
            if (want and t not in want) or (a.no_belts and e[4] == "conveyor"):
                continue
            print("r%4d %-3s remove %-11s (%2d,%2d) d %s" % (r, nm[t], e[4], e[5], e[6], dd((e[5], e[6]), t)))
        elif k in ("attack", "heal"):
            t = e[3]
            if want and t not in want:
                continue
            s = stand.get((e[6], e[7]))
            print("r%4d %-3s %-6s bot%s at (%2d,%2d) -> (%2d,%2d) %s" % (
                r, nm[t], k, str(e[2])[-4:], e[4], e[5], e[6], e[7], ("%s %s" % (nm[s[0]], s[1])) if s else "-"))
        elif k == "build_action":
            continue
        elif k == "fire":
            t = e[2]
            if want and t not in want:
                continue
            if e[3] == "spike":
                continue          # spike strikes are summarised through the damage rows
            print("r%4d %-3s fire   %-8s (%2d,%2d) -> (%2d,%2d)" % (r, nm.get(t, "?"), e[3], e[4], e[5], e[6], e[7]))
        elif k == "mine":
            v = life.get(e[3])
            print("r%4d MINE   mine %s at (%2d,%2d) victim %s %s" % (r, str(e[2])[-4:], e[4], e[5],
                                                                  nm.get(v["team"]) if v else "?", v["kind"] if v else "?"))
        elif k == "damage":
            t = e[3]
            if want and t not in want:
                continue
            print("r%4d %-3s dmg    %-11s (%2d,%2d) %d -> hp %d" % (r, nm[t], e[4], e[5], e[6], e[7], e[8]))


if __name__ == "__main__":
    main()
