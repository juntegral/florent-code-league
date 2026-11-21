#!/usr/bin/env python3
"""Step 2-4 of docs/replay-reading-draft.md for one Big O dissect game (dissect_games.py labels D1-D6; expectation:
bigo_expectation.md, committed before the games were played): a copy of deepread_v11.py with the game list of
dissect_games.py (it refuses any other game) and two more timeline kinds for E6: our turret shots on an enemy building
("US gunner shots on their gunner xN"), enemy heals on an enemy turret at our home (Chebyshev <= 8 of our core block).

  python3 -I experiments/2026-11-21-v11-server/dissect_read.py D1 [--from R --to R]
Timeline lines (one per round with something at our home; "home" = Chebyshev <= 8 from our core block, or beside a
building of ours for enemy placements):
  THEM  enemy builder attacks on a building of ours (runs of the same attacker and tile are merged: rounds a-b, n hits),
        enemy buildings placed at home (kind, tile, core+dx,dy), enemy turret/spike shots on buildings of ours.
  US    store: cls changes (0 INTACT 1 PRESSED 2 CUT), new alert episodes (tile, responder), phase changes; our heals on
        line tiles (healer alias), our line losses (kind, tile, cause), rebuilds of a lost tile (round gap, builder),
        our spikes / gunners / sentinels / barriers placed at home, R_REOPEN / R_THREAT reports.
Builder aliases: e1, e2 ... enemy builders by birth; u1, u2 ... ours by birth (with the comms number when named)."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
import scene  # noqa: E402
import games_v11  # noqa: E402,F401
import dissect_games  # noqa: E402

decode = rr.decode
LINE = ("conveyor", "harvester", "splitter")


def cheb_block(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--from", dest="a", type=int, default=0)
    ap.add_argument("--to", dest="b", type=int, default=10 ** 6)
    ap.add_argument("--every", type=int, default=10)
    A = ap.parse_args()
    sel = {x["label"]: x for x in dissect_games.games()}
    if A.label not in sel:
        sys.exit("not a dissect game: " + A.label)
    g = sel[A.label]
    gid = g["gid"]
    path = rr.open_game(g)
    us = g["us"]
    them = "B" if us == "A" else "A"
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    rp = decode.read_replay(path)
    D = decode.decode(path, with_entities=True)
    st = scene.store_series(rp, us)
    N = len(st)
    core = tuple(s["cores"][us])
    ecore = tuple(s["cores"][them])
    print("%s %s vs %s, map %s, our seat %s, our core %s, enemy core %s, result %s by %s at r%d" % (
        A.label, gid, g["opponent"], g["map"], us, core, ecore, "WIN" if g["won"] else "LOSS", s["win_condition"], s["turns"] - 1))
    print("milestones: %s" % ms)
    # aliases
    ali = {}
    ne = nu = 0
    for lf in sorted(D["lifetimes"], key=lambda x: (x["born"], x["id"])):
        if lf["kind"] != "builder_bot":
            continue
        if lf["team"] == us:
            nu += 1
            ali[lf["id"]] = "u%d" % nu
        else:
            ne += 1
            ali[lf["id"]] = "e%d" % ne
    num_of = {}
    for c in st:
        if c[2]:
            for lf in D["lifetimes"]:
                if lf["id"] & 0xFFFFFFFF == c[2]:
                    num_of[lf["id"]] = c[3] & 63
    for k, v in list(ali.items()):
        if k in num_of:
            ali[k] = "%s(#%d)" % (v, num_of[k])
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    # 10-round table
    print("\nround | us: conn(v) harv stock ti ammo phase cls builders core | them: conn harv builders core turrets")
    for o in s["rows"]:
        r = o["r"]
        if r % A.every and r != N - 1:
            continue
        if not (A.a <= r <= A.b):
            continue
        cls = (st[r][0] >> 27) & 3
        print("%4d | %2d(%d) %2d %4d %4d %4d %s %d %d %3d | %2d %2d %d %3d %s" % (
            r, o["us"]["conn"], o["us"]["conn_v"], o["us"]["harv"], o["stock"], o["us"]["ti"], o["us"]["ammo"], o["phase"], cls,
            o["us"]["builders"], o["us"]["core"], o["them"]["conn"], o["them"]["harv"], o["them"]["builders"], o["them"]["core"],
            o["them"]["tur"]))
    # timeline
    ev_by = {}
    for ev in D["events"]:
        ev_by.setdefault(ev[0], []).append(ev)
    tile = {}
    dmg_prev = set()
    lost = {}
    last_cls = 0
    last_ph = 0
    alert_last = {}
    runs = {}
    repl = {12: None, 13: None}
    lines = []
    for r in range(N):
        out = []
        evs = ev_by.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        shots = {}
        for e in evs:
            k = e[1]
            if k == "attack" and e[3] == them:
                b = tile.get((e[6], e[7]))
                what = "%s(%s)" % (b[1], "ours" if b[2] == us else "theirs") if b else "empty"
                if b and b[2] == us:
                    key = (e[2], e[6], e[7])
                    rn = runs.get(key)
                    if rn and rn[1] >= r - 2:
                        rn[1] = r
                        rn[2] += 1
                    else:
                        runs[key] = [r, r, 1, what]
                        out.append("THEM %s at (%d,%d) hits %s at (%d,%d) core+%d,%d d%d" % (
                            ali.get(e[2], e[2]), e[4], e[5], what, e[6], e[7], e[6] - core[0], e[7] - core[1],
                            cheb_block((e[6], e[7]), core)))
            elif k == "fire" and e[2] == them:
                b = tile.get((e[6], e[7]))
                if b and b[2] == us:
                    shots.setdefault((e[3], b[1]), 0)
                    shots[(e[3], b[1])] += 1
            elif k == "fire" and e[2] == us:
                b = tile.get((e[6], e[7]))
                if b and b[2] == them:
                    shots.setdefault(("US " + e[3], "their " + b[1]), 0)
                    shots[("US " + e[3], "their " + b[1])] += 1
            elif k == "heal" and e[3] == them:
                b = tile.get((e[6], e[7]))
                if b and b[2] == them and b[1] in ("gunner", "sentinel", "spike", "launcher") and cheb_block((e[6], e[7]), core) <= 8:
                    out.append("THEM %s heals their %s at (%d,%d)" % (ali.get(e[2], e[2]), b[1], e[6], e[7]))
            elif k == "place":
                _, _, bid, t, kind, x, y, h = e
                if kind not in ("builder_bot", "core"):
                    near_ours = any(tile.get((x + a, y + b2), (0, 0, None))[2] == us for a in (-1, 0, 1) for b2 in (-1, 0, 1))
                    if t == them and (cheb_block((x, y), core) <= 8 or near_ours):
                        out.append("THEM places %s at (%d,%d) core+%d,%d d%d%s" % (kind, x, y, x - core[0], y - core[1],
                                                                                 cheb_block((x, y), core), " beside ours" if near_ours else ""))
                    if t == us and kind in LINE and (x, y) in lost and r - lost[(x, y)] <= 10:
                        bs = [ali.get(b2[2], b2[2]) for b2 in evs if b2[1] == "build_action" and (b2[6], b2[7]) == (x, y)]
                        out.append("US rebuilds %s at (%d,%d) %d rounds after its loss by %s" % (kind, x, y, r - lost[(x, y)], bs))
                    if t == us and kind in ("spike", "gunner", "sentinel", "barrier", "launcher") and cheb_block((x, y), core) <= 8:
                        out.append("US places %s at (%d,%d) core+%d,%d" % (kind, x, y, x - core[0], y - core[1]))
                    tile[(x, y)] = (bid, kind, t)
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if t == us and kind in LINE + ("spike", "gunner", "sentinel", "barrier") and (bid in dmg or bid in dmg_prev):
                    cause = []
                    for q in (r - 1, r):
                        for e2 in ev_by.get(q, []):
                            if e2[1] == "attack" and e2[3] == them and (e2[6], e2[7]) == (x, y):
                                cause.append("builder")
                            if e2[1] == "fire" and e2[2] == them and ((e2[6], e2[7]) == (x, y) or (
                                    e2[3] == "spike" and max(abs(e2[4] - x), abs(e2[5] - y)) <= 1)):
                                cause.append(e2[3])
                    lost[(x, y)] = r
                    out.append("US loses %s at (%d,%d) core+%d,%d d%d by %s" % (kind, x, y, x - core[0], y - core[1],
                                                                             cheb_block((x, y), core), sorted(set(cause)) or "?"))
                if t == them and cheb_block((x, y), core) <= 8 and kind not in ("builder_bot",):
                    out.append("THEM loses %s at (%d,%d)" % (kind, x, y))
                if kind == "builder_bot" and bid in ali:
                    out.append("%s builder %s dies at (%d,%d)%s" % ("US" if t == us else "THEM", ali[bid], x, y,
                                                                   " (damaged)" if bid in dmg or bid in dmg_prev else ""))
            elif k == "heal" and e[3] == us:
                b = tile.get((e[6], e[7]))
                if b and b[2] == us and b[1] in LINE:
                    out.append("US %s heals %s at (%d,%d)" % (ali.get(e[2], e[2]), b[1], e[6], e[7]))
            elif k == "attack" and e[3] == us:
                b = tile.get((e[6], e[7]))
                if b and b[2] == them:
                    out.append("US %s hits their %s at (%d,%d)" % (ali.get(e[2], e[2]), b[1], e[6], e[7]))
        for (sk, bk), n in sorted(shots.items()):
            out.append(("%s shots on %s x%d" % (sk, bk, n)) if sk.startswith("US ") else ("THEM %s shots on our %s x%d" % (sk, bk, n)))
        h, q = st[r][0], st[r][11]
        cls = (h >> 27) & 3
        ph = (h >> 18) & 7 if (h >> 24) & 1 else 0
        if cls != last_cls:
            out.append("STORE cls %d -> %d" % (last_cls, cls))
            last_cls = cls
        if ph != last_ph:
            out.append("STORE phase %d -> %d squad %s" % (last_ph, ph, [i for i in range(7) if (q & 127) >> i & 1]))
            last_ph = ph
        if (q >> 31) & 1:
            T = ((q >> 19) & 63, (q >> 25) & 63)
            if alert_last.get(T) is None or r - alert_last[T] > 10:
                out.append("STORE alert (%d,%d) responder #%d" % (T[0], T[1], (h >> 29) & 7))
            alert_last[T] = r
        for sl in (12, 13):
            v = st[r][sl]
            if v != repl[sl] and (v >> 31) & 1 and (v >> 12) & 15 in (6, 14):
                typ = (v >> 12) & 15
                out.append("REPORT #%d %s (%d,%d) status %d" % ((v >> 16) & 63, "R_THREAT" if typ == 6 else "R_REOPEN", v & 63,
                                                                (v >> 6) & 63, ((v >> 22) & 7) if typ == 6 else 0))
            repl[sl] = v
        dmg_prev = dmg
        if out and A.a <= r <= A.b:
            lines.append("r%-4d %s" % (r, " | ".join(out)))
    print("\ntimeline")
    for l in lines:
        print(l)
    print("\nattack runs (attacker, tile, rounds, hits, target): %s" % sorted(
        [(ali.get(k[0], k[0]), (k[1], k[2]), "%d-%d" % (v[0], v[1]), v[2], v[3]) for k, v in runs.items()], key=lambda x: x[2])[:60])


if __name__ == "__main__":
    main()
