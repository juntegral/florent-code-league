#!/usr/bin/env python3
"""E1-E6 of bigo_expectation.md section 4 on the six Big O dissect games (dissect_games.py, labels D1-D6), with the
detectors that wrote the expectation's reference numbers, run unchanged:
  E1  first round an enemy builder attacks a line tile of ours: min hit r0 of scene_server.one() (as bigo_blocks.py
      "1st hit"). Window from the expectation: hallands r46-r53, tjorn r17-r78, heimaey r24-r39.
  E2  healing share of our builder-rounds in rounds 0-300: tied.one() (as tied.txt). Line: >= 0.15 on hallands, heimaey.
  E3  in a game where E2 stood (hallands, heimaey: tjorn has no E2 line, so no E3 case there; conservative reading,
      changed after the first run) with the first hit before stock 60 (or stock 60 never comes): stock 60
      (rr.milestones) later than the v4d plan-win 80th percentile (hallands r160, heimaey r51, tjorn r39) or never.
      Otherwise the line has no case in that game (undecidable there).
  E4  rounds with a live enemy spike within Chebyshev 1 of one of our 12 ring tiles: switch_scenes.one() ring_spike_rounds.
  E5  (i) pressure rounds: PREP rounds (head phase 0) with cls != INTACT, stock >= 60 and titanium >= need_ti (model:
      localplan.plan_rows, as bigo_prep.py), counted as runs; a run longer than 2 rounds is a miss.
      (ii) every pressed departure of switch_scenes.one(): squad (mask over [r, r+3]) size against min(3, builders - 1)
      with builders = our builders alive at r (upper bound of the candidates), and the loose holders.
  E6  (tjorn; reported on every map) enemy gunners placed at Chebyshev <= 3 of our core block before our PLACE (head phase
      2) or the end: first such round; after it and before stock 140 (or the end): our gunners placed (count), lost to an
      enemy gunner/sentinel shot, minimum ammo and the first round ammo < 40. Line: gunners placed >= 3 and ammo < 40
      before stock 140.
Extra (not E lines, for questions (a)-(c), defined before the first run): per game the plan milestones, enemy builders
alive at r50/100/150/200 and the max, our builders, heal rounds per builder of ours in r0-300 and before stock 60, the
enemy gunner duel (our gunner shots, their gunner's damage taken, enemy heals on an enemy turret tile, enemy turret deaths).
Reference (added after the first run, for question (b)): the E6 block of the earlier v11 tjorn game B2
(bigo_deep_selection.json, read in verdict.md 4), on which E6 was written.
  python3 -I experiments/2026-11-21-v11-server/dissect_scan.py OUT.jsonl > dissect_scan.txt"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402,F401  (puts the v10-server and replay-reading folders on sys.path)
import dissect_games  # noqa: E402
import scene_server  # noqa: E402
import switch_scenes  # noqa: E402
import tied  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v11-local"))
import rr  # noqa: E402
import localplan  # noqa: E402
import scene  # noqa: E402

E1W = {"hallands": (46, 53), "tjorn": (17, 78), "heimaey": (24, 39)}
E3D = {"hallands": 160, "heimaey": 51, "tjorn": 39}


def cheb_block(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def one(g):
    out = {"label": g["label"], "meta": g}
    sc = scene_server.one(g)
    if "refused" in sc or "error" in sc:
        return {"label": g["label"], "meta": g, "fail": sc}
    sw = switch_scenes.one(g)
    _, alive, hb, two, multi = tied.one(g)
    path = rr.open_game(g)
    us = g["us"]
    them = "B" if us == "A" else "A"
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    D = rr.decode.decode(path, with_entities=True)
    st = scene.store_series(rr.decode.read_replay(path), us)
    N = len(st)
    core = tuple(s["cores"][us])
    rows = localplan.plan_rows(path, us, D=D)
    # E1
    hits = sc.get("hits", [])
    out["first_hit"] = min([e["r0"] for e in hits]) if hits else None
    out["hit_eps"] = len(hits)
    out["hit_eps_healed"] = sum(1 for e in hits if e.get("heals"))
    # E2
    out["share"] = hb / float(alive) if alive else None
    out["builder_rounds"] = alive
    out["heal_rounds"] = hb
    out["two_healers"] = two
    out["two_holders"] = multi
    out["ms"] = ms
    # E4
    out["ring_spike_rounds"] = sw["ring_spike_rounds"]
    out["spawn_deaths"] = sw["spawn_deaths"]
    # E5 (i)
    runs = []
    cur = None
    for r, x in enumerate(rows):
        head = st[r][0] if r < N and st[r] else 0
        cls = (head >> 27) & 3
        ok = x["phase"] == 0 and cls != 0 and x["stock"] >= 60 and x["ti"] >= x["need_ti"]
        if ok:
            if cur and cur[1] == r - 1:
                cur[1] = r
            else:
                cur = [r, r]
                runs.append(cur)
    out["pressure_runs"] = runs
    # E5 (ii)
    deps = []
    for d in sw["deps"]:
        deps.append({"r": d["r"], "cls": d["cls"], "squad": d["squad_r3"], "builders": d["builders"],
                     "rule": min(3, d["builders"] - 1), "holders": d.get("loose", {}).get("holders"),
                     "violation": d.get("loose", {}).get("violation")})
    out["deps"] = deps
    out["timeline"] = sw["timeline"]
    # builders over time
    lts = D["lifetimes"]

    def nb(team, r):
        return sum(1 for lf in lts if lf["team"] == team and lf["kind"] == "builder_bot" and lf["born"] <= r
                   and (lf["died"] is None or lf["died"] > r))
    out["builders"] = {"us": {q: nb(us, q) for q in (50, 100, 150, 200) if q < N},
                       "them": {q: nb(them, q) for q in (50, 100, 150, 200) if q < N},
                       "them_max": max(nb(them, q) for q in range(0, N, 5))}
    # heal rounds per builder (r0-300, and before stock 60)
    s60 = ms["stock60"] if ms["stock60"] is not None else N
    hr = {}
    for e in D["events"]:
        if e[1] == "heal" and e[3] == us and e[0] < 300:
            hr.setdefault(e[2], set()).add(e[0])
    out["heal_by_builder"] = sorted([(len(v), sum(1 for q in v if q < s60), min(v), max(v)) for v in hr.values()], reverse=True)
    # E6 and the gunner duel
    tile = {}
    egun = []          # (round, id, x, y, kind)
    place = ms["place"] if ms["place"] is not None else N
    s140 = ms["stock140"] if ms["stock140"] is not None else N
    our_g = []         # [placed r, x, y, id, died r, cause]
    shots_us = 0
    shots_on_eg = 0
    eheal_tur = 0
    edeath = []
    eturr = {}
    life = {lf["id"]: lf for lf in lts}
    ev_by = {}
    for ev in D["events"]:
        ev_by.setdefault(ev[0], []).append(ev)
    for r in range(N):
        for e in ev_by.get(r, []):
            k = e[1]
            if k == "place":
                _, _, bid, t, kind, x, y, h = e
                tile[(x, y)] = (bid, kind, t)
                if t == them and kind in ("gunner", "sentinel") and cheb_block((x, y), core) <= 3:
                    egun.append((r, bid, x, y, kind))
                if t == them and kind in ("gunner", "sentinel", "spike", "launcher"):
                    eturr[bid] = (kind, x, y, r)
                if t == us and kind == "gunner":
                    our_g.append([r, x, y, bid, None, None])
            elif k == "remove":
                _, _, bid, t, kind, x, y = e
                if tile.get((x, y), (None,))[0] == bid:
                    del tile[(x, y)]
                if bid in eturr:
                    edeath.append((r, eturr[bid][0], x, y, r - eturr[bid][3]))
                for gg in our_g:
                    if gg[3] == bid and gg[4] is None:
                        gg[4] = r
                        cause = set()
                        for q in (r - 1, r):
                            for e2 in ev_by.get(q, []):
                                if e2[1] == "fire" and e2[2] == them and (e2[6], e2[7]) == (x, y):
                                    cause.add(e2[3])
                                if e2[1] == "attack" and e2[3] == them and (e2[6], e2[7]) == (x, y):
                                    cause.add("builder")
                        gg[5] = sorted(cause)
            elif k == "fire" and e[2] == us and e[3] == "gunner":
                shots_us += 1
                b = tile.get((e[6], e[7]))
                if b and b[2] == them and b[1] in ("gunner", "sentinel"):
                    shots_on_eg += 1
            elif k == "heal" and e[3] == them:
                b = tile.get((e[6], e[7]))
                if b and b[2] == them and b[1] in ("gunner", "sentinel", "spike", "launcher"):
                    eheal_tur += 1
    first_eg = next((x for x in egun if x[0] < place), None)
    e6 = {"first_enemy_gunner": first_eg, "enemy_gunners_near_core": len(egun)}
    if first_eg:
        r0 = first_eg[0]
        win = [gg for gg in our_g if r0 <= gg[0] < s140]
        am = [D["rounds"][r][us]["ammo"] for r in range(r0, min(s140, N))]
        e6.update({"our_gunners_placed": len(win), "lost_to_turret": sum(1 for gg in win if gg[5] and set(gg[5]) & {"gunner", "sentinel"}),
                   "ammo_at_first": D["rounds"][r0][us]["ammo"], "ammo_min": min(am) if am else None,
                   "ammo_below40": next((r for r in range(r0, min(s140, N)) if D["rounds"][r][us]["ammo"] < 40), None),
                   "our_gunners": [(gg[0], gg[1], gg[2], gg[4], gg[5]) for gg in win][:12]})
    e6.update({"our_gunners_total": len(our_g), "our_gunner_shots": shots_us, "our_shots_on_enemy_turret": shots_on_eg,
               "enemy_heals_on_turret": eheal_tur, "enemy_turret_deaths": edeath[:12]})
    out["e6"] = e6
    out["end"] = {"turns": N, "our_core": D["rounds"][N - 1][us]["core_hp"], "their_core": D["rounds"][N - 1][them]["core_hp"],
                  "ti_coll_us": D["rounds"][N - 1][us]["titanium_collected"], "ti_coll_them": D["rounds"][N - 1][them]["titanium_collected"]}
    return out


def verdicts(x):
    g = x["meta"]
    m = g["map"]
    v = {}
    a, b = E1W[m]
    fh = x["first_hit"]
    v["E1"] = "undecidable (no hit)" if fh is None else ("hit" if a <= fh <= b else "miss (r%d outside r%d-r%d)" % (fh, a, b))
    sh = x["share"]
    if m in ("hallands", "heimaey"):
        v["E2"] = "hit" if sh >= 0.15 else "miss"
    else:
        v["E2"] = "no line on %s" % m
    s60 = x["ms"]["stock60"]
    if m not in ("hallands", "heimaey"):
        # E3 is conditioned on "E2가 선 판"; E2 has no line on tjorn, so (conservative reading) E3 has no case there
        v["E3"] = "undecidable (E2 has no line on %s; literal: share %.2f, first hit %s, stock60 %s)" % (m, sh, fh, s60)
    elif sh >= 0.15 and fh is not None and (s60 is None or fh < s60):
        v["E3"] = "hit" if (s60 is None or s60 > E3D[m]) else "miss (stock60 r%d <= r%d)" % (s60, E3D[m])
    else:
        v["E3"] = "undecidable (share %.2f, first hit %s, stock60 %s)" % (sh, fh, s60)
    v["E4"] = "hit" if x["ring_spike_rounds"] == 0 else "miss (%d rounds)" % x["ring_spike_rounds"]
    long_runs = [r for r in x["pressure_runs"] if r[1] - r[0] + 1 > 2]
    pd = [d for d in x["deps"] if d["cls"]]
    bad = [d for d in pd if len(d["squad"]) != d["rule"] and not d["holders"]]
    if long_runs or bad:
        v["E5"] = "miss (runs %s, squads %s)" % (long_runs, bad)
    elif not pd and not x["pressure_runs"]:
        v["E5"] = "hit (no pressure round, no pressed departure)"
    else:
        v["E5"] = "hit"
    e6 = x["e6"]
    if e6["first_enemy_gunner"] is None:
        v["E6"] = "undecidable (no enemy gunner within 3 of our core before PLACE)"
    else:
        ok = e6["our_gunners_placed"] >= 3 and e6["ammo_below40"] is not None
        v["E6"] = "hit" if ok else "miss"
        if m != "tjorn":
            v["E6"] += " (not tjorn: scene only)"
    return v


def main():
    G = dissect_games.games()
    with mp.Pool(2) as pool:
        res = pool.map(one, G, chunksize=1)
    with open(sys.argv[1], "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    bad = [x for x in res if "fail" in x]
    print("games %d, refused/errors %d %s" % (len(res), len(bad), bad))
    for x in res:
        if "fail" in x:
            continue
        g = x["meta"]
        print("\n==== %s %s %s seat %s %s %s r%d opp_version %s" % (x["label"], g["gid"], g["map"], g["us"], "W" if g["won"] else "L",
                                                                 g["win_condition"], x["end"]["turns"] - 1, g["opp_version"]))
        print("  milestones %s" % x["ms"])
        print("  end: our core %s, their core %s, Ti collected us %s them %s" % (
            x["end"]["our_core"], x["end"]["their_core"], x["end"]["ti_coll_us"], x["end"]["ti_coll_them"]))
        print("  builders us %s, them %s (max %d)" % (x["builders"]["us"], x["builders"]["them"], x["builders"]["them_max"]))
        print("  E1 first hit r%s (hit episodes %d, healed %d)" % (x["first_hit"], x["hit_eps"], x["hit_eps_healed"]))
        print("  E2 r0-300 builder-rounds %d, healing %d (share %.3f), rounds >=2 healers one tile %d, rounds >=2 holders %d" % (
            x["builder_rounds"], x["heal_rounds"], x["share"], x["two_healers"], x["two_holders"]))
        print("     heal rounds per builder (r0-300, before stock60, first, last): %s" % x["heal_by_builder"])
        print("  E4 ring-spike rounds %d, spawn deaths %s" % (x["ring_spike_rounds"], x["spawn_deaths"]))
        print("  E5 pressure runs (PREP, cls!=0, stock>=60, Ti>=need) %s" % x["pressure_runs"])
        for d in x["deps"]:
            print("     departure r%d cls %d squad %s builders %d rule %d holders %s violation %s" % (
                d["r"], d["cls"], d["squad"], d["builders"], d["rule"], d["holders"], d["violation"]))
        print("  E6 %s" % json.dumps(x["e6"]))
        for k, val in verdicts(x).items():
            print("  -> %s %s" % (k, val))
    sel = {x["label"]: x for x in json.load(open(os.path.join(HERE, "bigo_deep_selection.json")))["games"]}
    g = dict(next(x for x in games_v11.games() if x["gid"] == sel["B2"]["gid"]), label="B2")
    x = one(g)
    print("\n==== reference B2 %s %s seat %s %s: E6 %s" % (g["gid"], g["map"], g["us"], "W" if g["won"] else "L", json.dumps(x["e6"])))


if __name__ == "__main__":
    main()
