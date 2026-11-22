#!/usr/bin/env python3
"""Selection argument 6: what happens to a spike that ANY opponent puts beside a listed team's line (third-party raids
as the only data on "would a counter-raid stand": we ourselves almost never did it, scan6 fwd rows).
Teams: the band set of ops/gauntlets.json and ranks 1-8 of loop/ladder/20261121T233325Z-ladder.json.
Games: every feature file in which a listed team plays (the pool() of experiments/scout/2026-11-22-layer01/scene_table.py:
Holdout.why + graphfeat.refuse_holdout for both team ids, sealed maps refused), and BEFORE any decode the verdict-only
maps lofoten, samso, inari are dropped by name. ops/cache/match_info is not read. Two worker processes.

Per seat of a listed team T (O = its opponent in that game):
  raid spike     a spike of O with a line tile of T (conveyor, harvester, splitter) alive on its 8 neighbours at some
                 round of its life; d = Chebyshev distance to T's 2x2 core block
  under cover    a spike of T stood on its 8 neighbours in the round it was placed (it is struck: R-SPK-01)
  life           rounds until it was removed (None = stood to the end of the game)
  cause          how it went: tspike = a spike of T stood beside it when it died; turret = a gunner/sentinel of T fired
                 at its tile in its last 2 rounds; builder = a builder of T attacked its tile in its last 3 rounds;
                 other = none of these (removed by its owner, or unknown)
  kills          line tiles of T on its 8 neighbours that were removed during its life
  theal          heal actions of T on a tile of its 8 neighbours during its first 16 rounds (line.heal-like answers)
  oheal          heal actions of O on the spike's own tile during its life (the raider keeps it alive)
  refeed         line tiles T placed on its 8 neighbours while it stood (our P10 in docs/selection-argument-5.md)
  conn           T's connected harvesters (graphfeat.flow_graph) the round before it was placed, and the least value in
                 the 16 rounds after

  python3 -I experiments/2026-11-22-selection-6/teams6.py > experiments/2026-11-22-selection-6/teams6.txt
writes teams6_rows.jsonl (one row a raid spike, counts only) and teams6_seats.jsonl (one row a seat).
  python3 -I experiments/2026-11-22-selection-6/teams6.py --tables > experiments/2026-11-22-selection-6/teams6_tables.txt
prints the tables from those two files (no replay opened)."""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import scene_table as S  # noqa: E402
import decode  # noqa: E402
import graphfeat as G  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT_MAPS = {"lofoten", "samso", "inari"}
LINE = ("conveyor", "harvester", "splitter")
US = "meowsaurus"


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def teams_of_interest():
    L = json.load(open(S.LADDER))["teams"]
    T = {x["team_id"]: {"name": x["team_name"], "rank": x["rank"], "tags": ["top8"]} for x in L if x["rank"] <= 8}
    band = json.load(open(os.path.join(ROOT, "ops", "gauntlets.json")))["sets"]["band"]["entries"]
    rk = {x["team_id"]: x["rank"] for x in L}
    for e in band:
        d = T.setdefault(e["team_id"], {"name": e["team"], "rank": rk.get(e["team_id"]), "tags": []})
        d["tags"].append("band")
    return T


def one(job):
    g, sides = job
    D = decode.decode(g["path"], with_entities=True)
    N = len(D["rounds"])
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    life = D["lifetimes"]
    need = {}
    spk = {}
    for t in sides:
        o = "B" if t == "A" else "A"
        tl = [lf for lf in life if lf["team"] == t and lf["kind"] in LINE]
        rs = []
        for s in life:
            if s["team"] != o or s["kind"] != "spike":
                continue
            s_end = s["died"] if s["died"] is not None else N
            near = [x for x in tl if max(abs(x["x"] - s["x"]), abs(x["y"] - s["y"])) <= 1
                    and x["born"] < s_end and (x["died"] is None or x["died"] > s["born"])]
            if near:
                rs.append((s, near))
        spk[t] = rs
        if rs:
            need[t] = True
    conn = {t: [] for t in need}
    if need:
        for st in G.iter_states(g["path"]):
            for t in need:
                gg = G.flow_graph(st, t)
                reach = G._reach_core(gg)
                conn[t].append(sum(1 for p, k in gg["nodes"].items() if k == "harvester" and p in reach))
    ev_r = {}
    for e in D["events"]:
        if e[1] in ("fire", "heal", "attack"):
            ev_r.setdefault(e[0], []).append(e)
    rows = []
    seats = []
    for t in sides:
        o = "B" if t == "A" else "A"
        tsp = [lf for lf in life if lf["team"] == t and lf["kind"] == "spike"]
        tl = [lf for lf in life if lf["team"] == t and lf["kind"] in LINE]
        seats.append({"gid": g["gid"], "map": g["map"], "team_id": g["teams"][t]["team_id"], "version": g["teams"][t].get("version"),
                      "opp": g["teams"][o]["team_name"], "won": g["winner"] == t, "raids": len(spk[t]), "rounds": N,
                      "line_built": len(tl)})
        for s, near in spk[t]:
            b = s["born"]
            s_end = s["died"] if s["died"] is not None else N

            def beside(lf, r):
                return max(abs(lf["x"] - s["x"]), abs(lf["y"] - s["y"])) <= 1 and lf["born"] <= r and (lf["died"] is None or lf["died"] > r)

            cover = any(beside(x, b) for x in tsp)
            cause = None
            if s["died"] is not None:
                r = s["died"]
                if any(beside(x, r - 1) or beside(x, r) for x in tsp):
                    cause = "tspike"
                else:
                    for q in (r, r - 1):
                        if any(e[1] == "fire" and e[2] == t and e[3] in ("gunner", "sentinel") and (e[6], e[7]) == (s["x"], s["y"])
                               for e in ev_r.get(q, ())):
                            cause = "turret"
                    if cause is None:
                        for q in (r, r - 1, r - 2):
                            if any(e[1] == "attack" and e[3] == t and (e[6], e[7]) == (s["x"], s["y"]) for e in ev_r.get(q, ())):
                                cause = "builder"
                cause = cause or "other"
            theal = oheal = 0
            for r in range(b, s_end + 1):
                for e in ev_r.get(r, ()):
                    if e[1] != "heal":
                        continue
                    if e[3] == t and r <= b + 16 and max(abs(e[6] - s["x"]), abs(e[7] - s["y"])) <= 1:
                        theal += 1
                    elif e[3] == o and (e[6], e[7]) == (s["x"], s["y"]):
                        oheal += 1
            kills = sum(1 for x in near if x["died"] is not None and b < x["died"] <= s_end)
            refeed = sum(1 for x in near if b < x["born"] < s_end)
            c = conn[t]
            c0 = c[b - 1] if 1 <= b <= len(c) else None
            cmin = min(c[b:min(len(c), b + 17)]) if b < len(c) else None
            rows.append({"gid": g["gid"], "map": g["map"], "team_id": g["teams"][t]["team_id"], "version": g["teams"][t].get("version"),
                         "raider": g["teams"][o]["team_name"], "born": b, "life": (s["died"] - b) if s["died"] is not None else None,
                         "left": N - b, "d": cheb_block(s["x"], s["y"], cores[t]), "cover": cover, "cause": cause, "kills": kills,
                         "near": len(near), "theal": theal, "oheal": oheal, "refeed": refeed, "c0": c0, "cmin": cmin,
                         "won": g["winner"] == t})
    return rows, seats


def med(xs):
    xs = sorted(xs)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def line(label, R):
    n = len(R)
    if not n:
        print("  %-34s n 0" % label)
        return
    dead = [x for x in R if x["life"] is not None]
    d16 = sum(1 for x in dead if x["life"] <= 16)
    # spikes that could be watched for 16 rounds (died, or stood >= 16 rounds before the game ended)
    w16 = [x for x in R if x["life"] is not None or x["left"] >= 16]
    cause = {}
    for x in dead:
        cause[x["cause"]] = cause.get(x["cause"], 0) + 1
    had = [x for x in R if x["c0"]]
    cut1 = sum(1 for x in had if x["cmin"] is not None and x["cmin"] < x["c0"])
    cut0 = sum(1 for x in had if x["cmin"] == 0)
    print("  %-34s n %4d | gone<=16 %4d/%-4d stood to end %4d life med %-5s | cause %s | kills>=1 %4d med %-4s | theal>=1 %4d | oheal>=1 %4d | refeed>=1 %4d | conn>0 before %4d: cut %4d, to 0 %4d" % (
        label, n, d16, len(w16), n - len(dead), med([x["life"] for x in dead]),
        " ".join("%s %d" % kv for kv in sorted(cause.items())) or "-",
        sum(1 for x in R if x["kills"] >= 1), med([x["kills"] for x in R]),
        sum(1 for x in R if x["theal"] >= 1), sum(1 for x in R if x["oheal"] >= 1), sum(1 for x in R if x["refeed"] >= 1),
        len(had), cut1, cut0))


def tables(T, rows, seats):
    # oresund (the scripted economy map, bots/v11/config.py) is left out of the tables: no raid spike stood there
    n_or = sum(1 for s in seats if s["map"] == "oresund")
    assert not any(x["map"] == "oresund" for x in rows)
    seats = [s for s in seats if s["map"] != "oresund"]
    print("tables without oresund: %d seats dropped (0 raid spikes there), %d seats left" % (n_or, len(seats)))
    print("rows written to teams6_rows.jsonl and teams6_seats.jsonl; tables: teams6.py --tables > teams6_tables.txt")
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
