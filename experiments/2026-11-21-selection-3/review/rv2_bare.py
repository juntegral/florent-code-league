#!/usr/bin/env python3
"""Review check 2 of docs/selection-argument-3.md (independent reviewer): the "bare" shooter rounds (P10-P11, S3/refute3b.py
and refute3c.py) replayed through the gates of bots/v11/defend.py as far as a replay shows them. Same game lists and
refusals as S3/refute3b.py. New definitions (the reviewer's, not the argument's):

  bare round   as S3/refute3b.py: an eligible shooter (stood >= 20 rounds after its first core shot), within r^2 50 of our
               core block centre, no spike of ours on its 8 neighbours, no gunner of ours in line geometry.
  home builder a builder of ours whose Manhattan distance to the core block is <= heal_radius 8 + 6 (bots/v11/defend.py:120
               with builder.py dist_core = dx + dy; S3/refute3b.py used Chebyshev 14).
  threats      defend.py threats(): enemy sentinel/gunner with (x - cx)^2 + (y - cy)^2 <= turret_r2 50 from the core
               position (cx, cy) = the block's low corner (builder.core_xy), OR any enemy turret (gunner, sentinel,
               launcher, spike) on the 8 neighbours of one of our conveyors, harvesters or core tiles; minus covered()
               (our spike on its 8 neighbours or our gunner in line geometry). Replay truth stands in for the builder's
               map memory (bots/v11/mapmem.py sense: memory is refreshed inside vision).
  scale        cost-scale model from the replay: 1 + 0.01 x (our conveyors + splitters + barriers + mines alive) + 0.05 x
               harvesters + 0.10 x (spikes + launchers) + 0.20 x (builder bots + gunners + sentinels) (doc:1334, doc:1395);
               spike and gunner cost floor(20 x scale) (doc:1688). Checked below on rounds where our only spend was one
               spike or one gunner (spend = d ti_coll - d ti from the series).
  gate per home builder (the first that applies, in defend.py order):
     other_first  the nearest open threat (Manhattan from the builder, defend.py:126-127) is not this shooter; split by
                  the kind of that nearer threat (an enemy spike there gets no spike answer at all: defend.py:142, and a
                  gunner only with ammo >= 24);
     tie          equal-distance tie with another open threat (dict order in the bot: not readable);
     gunner_path  use_gunner would hold (ngun < 2, ammo >= ammo_reserve 24, ti >= gunner cost): the bot looks for gunner
                  spots first (defend.py:136-140);
     unpaid       ti < spike cost + 20 (defend.py:142);
     nospot       no free neighbour tile (not wall/void, no building);
     open_gate    every gate a replay can see passes: the bot should have been walking to or building a spike.
  A round's label is the best label over its home builders (open_gate > gunner_path > unpaid > nospot > tie > other_first)
  or no_home_builder.

  python3 -I experiments/2026-11-21-selection-3/review/rv2_bare.py > experiments/2026-11-21-selection-3/review/rv2_bare.txt
  RV2_SLACK=10 python3 -I experiments/2026-11-21-selection-3/review/rv2_bare.py > experiments/2026-11-21-selection-3/review/rv2_bare_slack10.txt
  (the model cost was 10 above the spend in 145 of 618 check rounds and equal in 473: the sensitivity run lowers it by 10)
"""
import collections
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import calc3  # noqa: E402
from calc3 import rr, games_v11, dissect_games  # noqa: E402
from calc3e import lined  # noqa: E402

W1 = {"conveyor": 0.01, "splitter": 0.01, "barrier": 0.01, "mine": 0.01, "harvester": 0.05, "spike": 0.10,
      "launcher": 0.10, "builder_bot": 0.20, "gunner": 0.20, "sentinel": 0.20}
ORDER = ("open_gate", "gunner_path", "unpaid", "nospot", "tie", "other_first")
SLACK = int(os.environ.get("RV2_SLACK", "0"))   # titanium subtracted from the model cost (sensitivity run: 10)


def blockd(p, core):
    dx = max(core[0] - p[0], 0, p[0] - (core[0] + 1))
    dy = max(core[1] - p[1], 0, p[1] - (core[1] + 1))
    return dx, dy


def one(g):
    if g["map"] in calc3.SEALED:
        raise SystemExit("sealed map")
    path = rr.open_game(g)
    s = rr.cached_series(g)
    R = s["rows"]
    N = len(R)
    us = g["us"]
    them = "B" if us == "A" else "A"
    core = tuple(s["cores"][us])
    ct = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1))
    D = rr.decode.decode(path, with_entities=True)
    rows = D["header"]["rows"]
    Hh, Ww = len(rows), len(rows[0])
    ev = collections.defaultdict(list)
    for e in D["events"]:
        ev[e[0]].append(e)
    # scale per round from our lifetimes (alive in [born, died))
    dscale = collections.Counter()
    upos = collections.defaultdict(list)
    for lf in D["lifetimes"]:
        if lf["team"] != us or lf["kind"] == "core":
            continue
        w = W1.get(lf["kind"], 0.0)
        end = lf["died"] if lf.get("died") is not None else N
        dscale[lf["born"]] += w
        dscale[end] -= w
        if lf["kind"] == "builder_bot":
            pts = lf.get("path") or [[lf["born"], lf["x"], lf["y"]]]
            for i, (r0, x, y) in enumerate(pts):
                r1 = pts[i + 1][0] if i + 1 < len(pts) else end
                for r in range(r0, min(r1, N)):
                    upos[r].append((x, y))
    scale = []
    acc = 1.0
    for r in range(N):
        acc += dscale.get(r, 0.0)
        scale.append(acc)
    tile = {}
    mine = {}            # our conveyor/harvester tiles
    etur = {}            # id -> (x, y, kind)
    myspk = {}
    mygun = {}
    sh = {}
    lab = collections.Counter()
    nearer_kind = collections.Counter()
    per_sh = []
    check = []           # (kind, model cost, spend)
    for r in range(N):
        ours_place = []
        ours_other = 0
        for e in ev.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                if t == us:
                    ours_place.append(kind)
                if kind in ("builder_bot", "core"):
                    continue
                tile[(x, y)] = (bid, kind, t)
                if t == us and kind in ("conveyor", "harvester"):
                    mine[(x, y)] = bid
                if t == us and kind == "spike":
                    myspk[bid] = (x, y)
                if t == us and kind == "gunner":
                    mygun[bid] = (x, y)
                if t == them and kind in ("sentinel", "gunner", "launcher", "spike"):
                    etur[bid] = (x, y, kind)
            elif k in ("heal", "attack") and e[3] == us:
                ours_other += 1
            elif k == "fire" and e[2] == them and e[3] == "sentinel" and (e[6], e[7]) in ct:
                b = tile.get((e[4], e[5]))
                if b is not None and b[0] not in sh:
                    sh[b[0]] = {"f0": r, "gone": None, "lab": collections.Counter(), "opp": g["opponent"], "map": g["map"]}
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if mine.get((x, y)) == bid:
                    del mine[(x, y)]
                myspk.pop(bid, None)
                mygun.pop(bid, None)
                etur.pop(bid, None)
                if bid in sh:
                    sh[bid]["gone"] = r
        # scale check: one placement of ours this round, a spike or a gunner, no heal/attack of ours
        if r > 0 and len(ours_place) == 1 and ours_place[0] in ("spike", "gunner") and ours_other == 0:
            spend = (R[r]["us"]["ti_coll"] - R[r - 1]["us"]["ti_coll"]) - (R[r]["us"]["ti"] - R[r - 1]["us"]["ti"])
            check.append((ours_place[0], int(20 * scale[r - 1] + 1e-9), spend))
        # open threats (replay truth)
        live = []
        for bid, (x, y, kind) in etur.items():
            near = (x - core[0]) ** 2 + (y - core[1]) ** 2 <= 50 and kind in ("sentinel", "gunner")
            touch = any((x + dx, y + dy) in mine or (x + dx, y + dy) in ct for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if near or touch:
                live.append((bid, x, y, kind))
        def covered(x, y):
            return any(max(abs(q[0] - x), abs(q[1] - y)) <= 1 for q in myspk.values()) or \
                any(lined(q, (x, y)) for q in mygun.values())
        opn = [z for z in live if not covered(z[1], z[2])]
        ngun = sum(1 for q in mygun.values() if any(lined(q, (z[1], z[2])) for z in live))
        ammo = R[r]["us"]["ammo"]
        ti = R[r]["us"]["ti"]
        cost = int(20 * scale[r] + 1e-9) - SLACK
        home = [u for u in upos.get(r, []) if sum(blockd(u, core)) <= 14]
        for bid, v in sh.items():
            if v["gone"] is not None:
                continue
            z = next((z for z in opn if z[0] == bid), None)
            if z is None:
                continue
            if (z[1] - core[0] - 0.5) ** 2 + (z[2] - core[1] - 0.5) ** 2 > 50:
                continue
            if r - v["f0"] < 0:
                continue
            v.setdefault("rounds", []).append(r)
            best = None
            bestk = None
            for u in home:
                ds = sorted((abs(q[1] - u[0]) + abs(q[2] - u[1]), q[0], q[3]) for q in opn)
                d0 = ds[0][0]
                mine_d = abs(z[1] - u[0]) + abs(z[2] - u[1])
                if mine_d > d0:
                    l = "other_first"
                    k2 = ds[0][2]
                elif sum(1 for q in ds if q[0] == d0) > 1:
                    l = "tie"
                    k2 = None
                elif ngun < 2 and ammo >= 24 and ti >= cost:
                    l = "gunner_path"
                    k2 = None
                elif ti < cost + 20:
                    l = "unpaid"
                    k2 = None
                else:
                    free = [(z[1] + dx, z[2] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)
                            and 0 <= z[1] + dx < Ww and 0 <= z[2] + dy < Hh and rows[z[2] + dy][z[1] + dx] not in "15"
                            and (z[1] + dx, z[2] + dy) not in tile]
                    l = "nospot" if not free else "open_gate"
                    k2 = None
                if best is None or ORDER.index(l) < ORDER.index(best):
                    best = l
                    bestk = k2
            if best is None:
                best = "no_home_builder"
            v["lab"][best] += 1
            if best == "other_first":
                v["lab"]["other_first:" + str(bestk)] += 1
    out = []
    for bid, v in sh.items():
        life = (v["gone"] if v["gone"] is not None else N - 1) - v["f0"]
        if life >= 20 and v["lab"]:
            out.append({"opp": v["opp"], "map": v["map"], "f0": v["f0"], "lab": dict(v["lab"]),
                        "n": sum(c for k, c in v["lab"].items() if ":" not in k)})
    return {"tag": g["tag"], "sh": out, "check": check}


def main():
    G = [dict(g, tag=games_v11.NAME[g["version"]]) for g in games_v11.games()]
    G += [dict(g, tag="v11d") for g in dissect_games.games()]
    G = [g for g in G if g["map"] != calc3.ECO]
    with mp.Pool(2) as p:
        O = p.map(one, G)
    chk = [c for o in O for c in o["check"]]
    exact = sum(1 for c in chk if c[1] == c[2])
    print("SLACK (titanium taken off the model spike/gunner cost) = %d" % SLACK)
    print("scale model check: rounds where our only spend was one spike/gunner placement %d; model cost == spend in %d; |diff| <= 2 in %d" % (
        len(chk), exact, sum(1 for c in chk if abs(c[1] - c[2]) <= 2)))
    print("   examples (kind, model cost, spend): %s" % chk[:12])
    for t in ("v11", "v10", "v4d"):
        S = [v for o in O if o["tag"] == t for v in o["sh"]]
        tot = collections.Counter()
        for v in S:
            tot.update(v["lab"])
        n = sum(c for k, c in tot.items() if ":" not in k)
        print("\n== %s bare rounds %d (S3/refute3b.txt counts 926 / 354 / 3404 with Chebyshev 14 and no gate model)" % (t, n))
        for k in ORDER + ("no_home_builder",):
            print("   %-16s %5d (%.0f%%)" % (k, tot[k], 100.0 * tot[k] / max(n, 1)))
        print("   nearer threat kinds: %s" % sorted((k.split(":")[1], c) for k, c in tot.items() if k.startswith("other_first:")))
        S.sort(key=lambda v: -v["n"])
        top = S[0]["n"] if S else 0
        print("   concentration: largest single shooter %d of %d bare rounds (%.0f%%); top 3 %d" % (
            top, n, 100.0 * top / max(n, 1), sum(v["n"] for v in S[:3])))
        if t == "v11":
            for v in S:
                if v["n"] >= 10:
                    print("     %-9s %-8s f0 r%-4d bare %3d %s" % (v["opp"][:9], v["map"], v["f0"], v["n"],
                                                               {k: c for k, c in v["lab"].items() if ":" not in k}))


if __name__ == "__main__":
    main()
