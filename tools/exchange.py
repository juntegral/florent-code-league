#!/usr/bin/env python3
"""Opponent attack exchange table from server replays (docs/exchange-2026-12-01.md).

  python3 -I tools/exchange.py [--minver 55] [--out experiments/2026-12-01-exchange/exchange.json] [--limit N]

Games: rows of ops/scoreboard_rows.jsonl (server games of ours, not held out) with version >= minver and a replay in
$FLORENT_SCRATCH/replays.  One pass over the raw replay (tools/replay/decode.read_replay), standard library only.

Definitions (facts counted from the replay; the cost scale is rebuilt from the docs rule, not read from the replay):
 half(x,y): "us" if the tile is strictly nearer (squared Euclid) to our core centre than to theirs, "them" if farther, else "mid".
 scale (per team) = 100% + sum over its LIVE entities of +1 conveyor/splitter/barrier/mine, +5 harvester, +10 launcher/spike,
   +20 builder/gunner/sentinel (docs/florent-docs.md "Cost scaling"); price paid = round(base * scale before the build).
 (a) opp investment: Ti paid for every opp launcher (anywhere); every opp builder that is ever on our half (intruder; "thrown" =
   it made a move of Chebyshev length > 1, else "walking"); every opp spike/sentinel/gunner/barrier/mine placed on our half.
   Turns: intruder builder-rounds on our half, and builder_build actions of intruders while on our half.
 (b) damage: our harvesters/belts (conveyor+splitter) removed with hp <= 0 (killed; hp 0 is the only enemy-kill signal in the
   replay; removals with hp > 0 are our own deconstruction), valued at the price paid.  Income lost = rounds a killed Ti
   harvester stayed unreplaced on its tile (to the end of the game) * 2.5 Ti (10 Ti per 4 rounds, docs).  Belt cut rounds = rounds
   with >= 1 killed belt tile not yet rebuilt (count only; the income lost through a cut is not separable from the replay,
   so it is NOT in damage_ti).  Core damage = sum of negative hp deltas on our core, destroyed flag.
   damage_ti = killed value (harvesters + belts) + income lost by killed harvesters.  Our builders killed are listed apart.
 (c) response: our spike/sentinel/gunner/mine placed on our half at or after the first intrusion round and within Chebyshev 6
   of an opp builder or opp structure standing on our half at that round (resp_ti); resp_any_ti = same without the distance test.
   first_intrusion = first round an opp builder is on our half or an opp structure is placed there. resp_lag = first response - that.
 ratio = damage_ti / invest_ti (None when invest_ti = 0).
"""
import argparse
import glob
import json
import os
import statistics
import sys
from collections import defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "replay"))
import decode as D  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
BASE = {"conveyor": 3, "splitter": 6, "harvester": 20, "barrier": 3, "gunner": 20, "sentinel": 30, "launcher": 20,
        "spike": 20, "builder_bot": 30, "mine": 6}
PCT = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}
ATK_STRUCT = ("spike", "sentinel", "gunner", "barrier", "mine")
RESP_KINDS = ("spike", "sentinel", "gunner", "mine")
BELTS = ("conveyor", "splitter")
HARV_RATE = 2.5   # Ti per round per harvester (10 per 4 rounds)
NEAR = 6


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def analyze(args):
    path, us = args
    them = "B" if us == "A" else "A"
    rp = D.read_replay(path)
    mp = rp.get("map", {})
    cen = {}
    for c in mp.get("cores", []):
        x, y = D._pos(c.get("position"))
        cen[D.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)

    def half(x, y):
        du = (x - cen[us][0]) ** 2 + (y - cen[us][1]) ** 2
        dt = (x - cen[them][0]) ** 2 + (y - cen[them][1]) ** 2
        return "us" if du < dt else ("them" if du > dt else "mid")

    turns = rp.get("turns", [])
    nT = len(turns)
    ents = {}
    scale = {"A": 100, "B": 100}
    core_id = {}
    for c in mp.get("cores", []):
        t = D.team_name(c.get("team", 0))
        x, y = D._pos(c.get("position"))
        ents[c.get("id", 0)] = {"team": t, "kind": "core", "x": x, "y": y, "hp": D.CORE_HP, "paid": 0}
        core_id[t] = c.get("id", 0)
    g = defaultdict(float)
    intr = {}            # opp builder id -> {"paid", "thrown", "rounds"}
    first_intr = None
    first_resp = None
    killed = defaultdict(lambda: [0, 0])   # kind -> [count, Ti] of our kills
    harv_out = []         # (tile, round) of killed Ti harvesters
    belt_out = []
    rebuilt_h = defaultdict(list)   # tile -> rounds our harvester placed
    rebuilt_b = defaultdict(list)
    core_first = None
    core_dmg = 0
    core_dead = None
    resp_ti = resp_any = 0
    resp_n = 0
    thrown_ids = set()
    inv_struct = defaultdict(lambda: [0, 0])
    opp_launch = [0, 0]
    ours_builders_killed = 0
    for r, turn in enumerate(turns):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = D._kind_of(e)
                if kind is None or kind == "core":
                    continue
                t = D.team_name(e.get("team", 0))
                x, y = D._pos(e.get("position"))
                paid = int(round(BASE[kind] * scale[t] / 100.0))
                scale[t] += PCT[kind]
                res = e.get("harvester", {}).get("resource_type", 0) if kind == "harvester" else 0
                ents[e["id"]] = {"team": t, "kind": kind, "x": x, "y": y, "hp": e.get("hp", 0), "paid": paid, "res": res, "r0": r}
                h = half(x, y)
                if t == them:
                    if kind == "launcher":
                        opp_launch[0] += 1
                        opp_launch[1] += paid
                    elif kind == "builder_bot":
                        if h == "us":
                            intr.setdefault(e["id"], {"paid": paid, "thrown": False, "rounds": 0, "actions": 0})
                            if first_intr is None:
                                first_intr = r
                    elif kind in ATK_STRUCT and h == "us":
                        inv_struct[kind][0] += 1
                        inv_struct[kind][1] += paid
                        if first_intr is None:
                            first_intr = r
                else:
                    if kind == "harvester":
                        rebuilt_h[(x, y)].append(r)
                    elif kind in BELTS:
                        rebuilt_b[(x, y)].append(r)
                    if kind in RESP_KINDS and h == "us" and first_intr is not None:
                        resp_any += paid
                        near = False
                        for o in ents.values():
                            if o["team"] == them and o["kind"] != "core" and half(o["x"], o["y"]) == "us" and \
                                    (o["kind"] == "builder_bot" or o["kind"] in ATK_STRUCT) and cheb((o["x"], o["y"]), (x, y)) <= NEAR:
                                near = True
                                break
                        if near:
                            resp_ti += paid
                            resp_n += 1
                            if first_resp is None:
                                first_resp = r
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                e = ents.get(m.get("id", 0))
                if e:
                    to = D._pos(m.get("to"))
                    jump = cheb((e["x"], e["y"]), to)
                    e["x"], e["y"] = to
                    if e["team"] == them:
                        if jump > 1:
                            thrown_ids.add(m["id"])
                        if half(to[0], to[1]) == "us":
                            intr.setdefault(m["id"], {"paid": e["paid"], "thrown": False, "rounds": 0, "actions": 0})
                            if first_intr is None:
                                first_intr = r
            elif "builder_build" in u:
                b = ents.get(u["builder_build"].get("id", 0))
                if b and b["team"] == them and b["id" if False else "kind"] == "builder_bot":
                    pass
                bid = u["builder_build"].get("id", 0)
                if bid in intr and b and half(b["x"], b["y"]) == "us":
                    intr[bid]["actions"] += 1
            elif "update_hp" in u:
                h = u["update_hp"]
                e = ents.get(h.get("id", 0))
                if e:
                    e["hp"] += h.get("delta", 0)
                    if e["kind"] == "core" and e["team"] == us and h.get("delta", 0) < 0:
                        core_dmg += -h["delta"]
                        if core_first is None:
                            core_first = r
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                if e:
                    t = e["team"]
                    if e["kind"] == "core":
                        if t == us:
                            core_dead = r
                        continue
                    scale[t] -= PCT[e["kind"]]
                    if t == us and e["hp"] <= 0:
                        killed[e["kind"]][0] += 1
                        killed[e["kind"]][1] += e["paid"]
                        if e["kind"] == "harvester" and e.get("res") == 1:
                            harv_out.append(((e["x"], e["y"]), r))
                        elif e["kind"] in BELTS:
                            belt_out.append(((e["x"], e["y"]), r))
        # end of round: intruder builders on our half
        for i, d in intr.items():
            e = ents.get(i)
            if e and half(e["x"], e["y"]) == "us":
                d["rounds"] += 1
    for i, d in intr.items():
        d["thrown"] = i in thrown_ids
    # outage
    inc_lost = 0.0
    for tile, r in harv_out:
        nxt = [q for q in rebuilt_h.get(tile, []) if q > r]
        end = min(nxt) if nxt else nT
        inc_lost += (end - r) * HARV_RATE
    open_r = set()
    for tile, r in belt_out:
        nxt = [q for q in rebuilt_b.get(tile, []) if q > r]
        end = min(nxt) if nxt else nT
        open_r.update(range(r, end))
    cut_rounds = len(open_r)
    inv_builders_thrown = [d for d in intr.values() if d["thrown"]]
    inv_builders_walk = [d for d in intr.values() if not d["thrown"]]
    inv = {"launchers_n": opp_launch[0], "launchers_ti": opp_launch[1],
           "builders_thrown_n": len(inv_builders_thrown), "builders_thrown_ti": sum(d["paid"] for d in inv_builders_thrown),
           "builders_walk_n": len(inv_builders_walk), "builders_walk_ti": sum(d["paid"] for d in inv_builders_walk),
           "structs": {k: v for k, v in inv_struct.items()},
           "structs_ti": sum(v[1] for v in inv_struct.values()),
           "builder_rounds_on_our_half": sum(d["rounds"] for d in intr.values()),
           "build_actions_on_our_half": sum(d["actions"] for d in intr.values())}
    inv["invest_ti"] = inv["launchers_ti"] + inv["builders_thrown_ti"] + inv["builders_walk_ti"] + inv["structs_ti"]
    kv = {k: v for k, v in killed.items()}
    killed_ti = sum(kv.get(k, [0, 0])[1] for k in ("harvester",) + BELTS)
    dmg = {"harvesters_killed": kv.get("harvester", [0, 0]), "belts_killed": [kv.get("conveyor", [0, 0])[0] + kv.get("splitter", [0, 0])[0],
           kv.get("conveyor", [0, 0])[1] + kv.get("splitter", [0, 0])[1]],
           "killed_value_ti": killed_ti, "income_lost_ti": inc_lost, "belt_cut_rounds": cut_rounds,
           "builders_killed": kv.get("builder_bot", [0, 0]), "core_dmg": core_dmg, "core_first_dmg_round": core_first,
           "core_destroyed_round": core_dead}
    dmg["damage_ti"] = killed_ti + inc_lost
    resp = {"resp_ti": resp_ti, "resp_n": resp_n, "resp_any_ti": resp_any, "first_intrusion": first_intr, "first_response": first_resp,
            "resp_lag": (first_resp - first_intr) if (first_resp is not None and first_intr is not None) else None}
    win = D.team_name(rp["winner"]) if "winner" in rp else None
    return {"rounds": nT, "winner": win, "we_won": win == us, "win_condition": rp.get("win_condition"), "a": inv, "b": dmg, "c": resp,
            "ratio": (dmg["damage_ti"] / inv["invest_ti"]) if inv["invest_ti"] else None}


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def agg(games):
    n = len(games)
    inv = sum(g["a"]["invest_ti"] for g in games)
    dmg = sum(g["b"]["damage_ti"] for g in games)
    return {"n": n, "W": sum(1 for g in games if g["we_won"]), "L": sum(1 for g in games if not g["we_won"]),
            "core_destroyed_losses": sum(1 for g in games if (not g["we_won"]) and g["win_condition"] == "core_destroyed"),
            "invest_ti_mean": inv / n, "damage_ti_mean": dmg / n,
            "ratio_of_sums": (dmg / inv) if inv else None,
            "intrusion_games": sum(1 for g in games if g["c"]["first_intrusion"] is not None),
            "invest_turns_mean": sum(g["a"]["builder_rounds_on_our_half"] + g["a"]["build_actions_on_our_half"] for g in games) / n,
            "income_lost_mean": sum(g["b"]["income_lost_ti"] for g in games) / n,
            "belt_cut_rounds_mean": sum(g["b"]["belt_cut_rounds"] for g in games) / n,
            "core_dmg_mean": sum(g["b"]["core_dmg"] for g in games) / n,
            "resp_ti_mean": sum(g["c"]["resp_ti"] for g in games) / n,
            "first_intrusion_med": med([g["c"]["first_intrusion"] for g in games]),
            "resp_lag_med": med([g["c"]["resp_lag"] for g in games]),
            "no_response_games": sum(1 for g in games if g["c"]["first_intrusion"] is not None and g["c"]["first_response"] is None)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minver", type=int, default=55)
    ap.add_argument("--out", default=os.path.join(ROOT, "experiments", "2026-12-01-exchange", "exchange.json"))
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    rows = [r for r in rows if r.get("ver") is not None and r["ver"] >= a.minver and r.get("seat") in ("A", "B")
            and os.path.exists(os.path.join(REPLAYS, r["gid"] + ".replay26"))]
    if a.limit:
        rows = rows[:a.limit]
    with Pool(4) as p:
        res = p.map(analyze, [(os.path.join(REPLAYS, r["gid"] + ".replay26"), r["seat"]) for r in rows], chunksize=8)
    games = []
    for r, x in zip(rows, res):
        x.update({"gid": r["gid"], "ver": r["ver"], "opp": r["opp"], "map": r["map"], "seat": r["seat"]})
        games.append(x)
    cells = defaultdict(list)
    for g in games:
        cells[(g["opp"], g["map"], g["seat"])].append(g)
    cell_rows = []
    for (o, m, s), gs in sorted(cells.items()):
        d = agg(gs)
        d.update({"opp": o, "map": m, "seat": s})
        cell_rows.append(d)
    out = {"minver": a.minver, "n_games": len(games), "cells": cell_rows, "games": games}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("games", len(games), "cells", len(cell_rows), "->", a.out)


if __name__ == "__main__":
    main()
