#!/usr/bin/env python3
"""(d) The home at departure. For every departure of our squad (phase PREP -> GO in our store head, rr.phases) in our
version-5 band combat games (holdout-filtered, oresund excluded), the state of our home in the 10 rounds up to the
departure round rg (definitions fixed before the first run):
  line kill      a line tile of ours (exchange.py's definition) removed after damage in [rg-10, rg]
  conn drop      connected harvesters at rg below their maximum over [rg-20, rg]
  pressed        an enemy builder attack on, or an enemy turret shot at, a building of ours at home (Chebyshev <= 8 from
                 our core block, core excluded) in [rg-10, rg]
  enemy near     enemy builders within Chebyshev 4 of our core block at rg; entrance tiles holding an enemy building
  class          CUT = line kill or conn drop; PRESSED = pressed and not CUT; INTACT = neither
After the departure: PLACE / FIRE reached before the next return to PREP (or the end), conn at rg+30 minus conn at rg,
line kills in (rg, rg+30], the game result. A game can have several departures; tables count departures and games
(first departure only).
Usage: python3 -I experiments/2026-11-21-homecut-why/go_home.py     (writes go_home.jsonl, prints the tables)"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-20-replay-reading"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
from exchange import BELTS, cheb_block  # noqa: E402

G = rr.G
decode = rr.decode


def one(g):
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    us, them = g["us"], rr.other(g["us"])
    s = rr.cached_series(g)
    rows = s["rows"]
    ph = [o["phase"] for o in rows]
    deps = [r for r in range(1, len(ph)) if (ph[r] or 0) >= 1 and (ph[r - 1] or 0) == 0]
    if not deps:
        return {"gid": g["gid"], "deps": []}
    core = tuple(s["cores"][us])
    ent = [(core[0], core[1] - 1), (core[0] + 1, core[1] - 1), (core[0] + 2, core[1]), (core[0] + 2, core[1] + 1),
           (core[0], core[1] + 2), (core[0] + 1, core[1] + 2), (core[0] - 1, core[1]), (core[0] - 1, core[1] + 1)]
    D = decode.decode(path)
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    conn = [o["us"]["conn"] for o in rows]
    kills, pressed = [], []
    near, entb = {}, {}
    want = set(deps)
    line_prev, dmg_prev = set(), set()
    for st in G.iter_states(path):
        r = st.r
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            if e[1] == "attack" and e[3] == them:
                b = st.bld.get((e[6], e[7]))
                if b is not None and b["team"] == us and b["kind"] != "core" and cheb_block((e[6], e[7]), core) <= 8:
                    pressed.append(r)
            elif e[1] == "fire" and e[2] == them:
                b = st.bld.get((e[6], e[7]))
                if b is not None and b["team"] == us and b["kind"] != "core" and cheb_block((e[6], e[7]), core) <= 8:
                    pressed.append(r)
            elif e[1] == "remove" and e[3] == us and e[4] in BELTS + ("harvester",) and (e[2] in dmg or e[2] in dmg_prev) \
                    and (e[5], e[6]) in line_prev:
                kills.append(r)
        if r in want:
            near[r] = sum(1 for b in st.bots[them] if cheb_block((b["x"], b["y"]), core) <= 4)
            entb[r] = sum(1 for t in ent if t in st.bld and st.bld[t]["team"] == them)
        dmg_prev = dmg
        g_ = G.flow_graph(st, us)
        reach = G._reach_core(g_)
        line_prev = set(p for p, kk in g_["nodes"].items() if (kk in BELTS or kk == "harvester") and p in reach)
    out = []
    N = len(rows)
    for k, rg in enumerate(deps):
        nxt = next((r for r in range(rg + 1, N) if (ph[r] or 0) == 0 and (ph[r - 1] or 0) >= 1), N)
        lk = sum(1 for x in kills if rg - 10 <= x <= rg)
        cd = max(conn[max(0, rg - 20):rg + 1]) - conn[rg]
        pr = sum(1 for x in pressed if rg - 10 <= x <= rg)
        cls = "CUT" if (lk or cd > 0) else ("PRESSED" if pr else "INTACT")
        e30 = min(N - 1, rg + 30)
        out.append({"k": k, "rg": rg, "class": cls, "line_kills": lk, "conn_drop": cd, "pressed": pr, "conn": conn[rg],
                    "enemy_near": near.get(rg), "entrance_enemy": entb.get(rg),
                    "place": any((ph[r] or 0) >= 2 for r in range(rg, nxt)), "fire": any((ph[r] or 0) >= 3 for r in range(rg, nxt)),
                    "conn_d30": conn[e30] - conn[rg], "kills_after30": sum(1 for x in kills if rg < x <= rg + 30),
                    "stock": rows[rg]["stock"], "ti": rows[rg]["us"]["ti"]})
    return {"gid": g["gid"], "opponent": g["opponent"], "map": g["map"], "won": g["won"], "deps": out}


def main():
    games = [g for g in rr.band_games() if g["map"] != rr.ECO_MAP and not g["held_out"]]
    with mp.Pool(2) as pool:
        res = pool.map(one, games, chunksize=2)
    bad = [x for x in res if "refused" in x]
    with open(os.path.join(HERE, "go_home.jsonl"), "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    print("games %d, refused %d, games with a departure %d, departures %d" % (
        len(games), len(bad), sum(1 for x in res if x.get("deps")), sum(len(x.get("deps", [])) for x in res)))
    grp = lambda x: ("weak4" if x["opponent"] in rr.WEAK4 else ("5m_lev" if x["opponent"] in ("5m", "Leviathan") else "other"))  # noqa: E731
    for name, sel in (("all departures", lambda x: True), ("weak4", lambda x: grp(x) == "weak4"),
                      ("5m + Leviathan", lambda x: grp(x) == "5m_lev")):
        R = [x for x in res if x.get("deps") and sel(x)]
        print("=" * 100)
        print(name)
        for scope in ("first departure of each game", "every departure"):
            print("  %s:" % scope)
            for cls in ("INTACT", "PRESSED", "CUT"):
                rows = []
                for x in R:
                    ds = x["deps"][:1] if scope.startswith("first") else x["deps"]
                    rows += [(x, d) for d in ds if d["class"] == cls]
                if not rows:
                    print("    %-8s 0" % cls)
                    continue
                n = len(rows)
                gw = sum(1 for x, d in rows if x["won"])
                print("    %-8s %3d: game won %d, PLACE reached %d, FIRE reached %d, conn after 30 rounds lower %d / same %d / higher %d, line kills in the next 30 rounds > 0 in %d; enemy builders within 4 of our core at departure > 0 in %d; entrance tile held by the enemy > 0 in %d" % (
                    cls, n, gw, sum(1 for x, d in rows if d["place"]), sum(1 for x, d in rows if d["fire"]),
                    sum(1 for x, d in rows if d["conn_d30"] < 0), sum(1 for x, d in rows if d["conn_d30"] == 0),
                    sum(1 for x, d in rows if d["conn_d30"] > 0), sum(1 for x, d in rows if d["kills_after30"] > 0),
                    sum(1 for x, d in rows if (d["enemy_near"] or 0) > 0), sum(1 for x, d in rows if (d["entrance_enemy"] or 0) > 0)))


if __name__ == "__main__":
    main()
