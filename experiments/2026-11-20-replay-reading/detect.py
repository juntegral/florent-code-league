#!/usr/bin/env python3
"""Step 6: the causes found by the deep reading, as explicit detectors, counted over our version-5 band combat games
(allowed by tools/replay/holdout.py; oresund excluded), next to the six loss tags of tools/replay/losstag.py.

Definitions (one game, our side "us"; rounds are replay rounds; "before our FIRE" = before the first round our store
head shows phase FIRE, or the whole game when it never does):
  line tile      a conveyor/splitter of ours from which our core is reachable in the flow graph of the previous round
                 (graphfeat.flow_graph/_reach_core), or a harvester of ours connected in the previous round.
  line kill      a line tile removed after it took damage in that round or the one before. Means: "spike" (an enemy
                 spike fired at the tile within the 5 rounds up to the removal), "builder" (an enemy builder attacked
                 it within those rounds), "turret" (an enemy gunner/sentinel fired at it); several can apply.
  HOME_CUT       the first line kill before our FIRE in a round where our connected harvesters fall
                 (conn(r) < conn(r-1)). Recorded: round, tile, Chebyshev distance to our core block, means, conn before
                 and after, whether an enemy building stands on the killed tile within 10 rounds ("replaced").
  first_touch    the first round the enemy acts on our home: an enemy builder attack or turret shot at a building of
                 ours (not the core), or an enemy building placed on a tile next to (Chebyshev <= 1) a line tile of ours
                 or next to our core block.
  answers        between first_touch and the HOME_CUT round (inclusive): our builder attacks, our spikes/gunners/
                 sentinels placed, our heals of a non-core building of ours. NO_ANSWER = HOME_CUT and all three are 0.
  ENTRANCE       the largest number of our 8 entrance tiles (orthogonally beside the core block, bots/v4d/comms.py
                 entrance_tiles) holding an enemy building at one time before our FIRE; ENTRANCE_BLOCKED when >= 2,
                 RING_CLOSED when >= 6.
  STARVED        the game ends in a run of rounds with 0 connected harvesters of ours that is at least 30 rounds long.
  plan           plan.py's blocking reasons: stall_ti = rounds held at a titanium gate with enough voltium ("ti/cands"
                 in PREP, "ti<gate" in GO); TI_STALL when >= 50. plan_end = "no stock60" | "stock60, no GO" |
                 "GO, no PLACE" | "PLACE/FIRE".
Usage: python3 -I experiments/2026-11-20-replay-reading/detect.py          (writes detect.jsonl, prints the tables)"""
import json
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan  # noqa: E402
import rr  # noqa: E402

G = rr.G
decode = rr.decode
losstag = rr.losstag
BELTS = ("conveyor", "splitter")


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def one(g):
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    us, them = g["us"], rr.other(g["us"])
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    fire = ms["fire"] if ms["fire"] is not None else 10 ** 9
    D = decode.decode(path)
    core = tuple(s["cores"][us])
    ent = [(core[0], core[1] - 1), (core[0] + 1, core[1] - 1), (core[0] + 2, core[1]), (core[0] + 2, core[1] + 1),
           (core[0], core[1] + 2), (core[0] + 1, core[1] + 2), (core[0] - 1, core[1]), (core[0] - 1, core[1] + 1)]
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    conn = [o["us"]["conn"] for o in s["rows"]]
    line_prev, harv_prev = set(), set()
    dmg_prev = set()
    hits = {}                      # tile -> list of (round, means) of enemy action at it
    cut = None
    first_touch = None
    ent_max, ent_first2 = 0, None
    ours_att, ours_tur, ours_heal = [], [], []
    line_kills = 0
    for st in G.iter_states(path):
        r = st.r
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "attack":
                if e[3] == them:
                    t = (e[6], e[7])
                    b = st.bld.get(t)
                    hits.setdefault(t, []).append((r, "builder"))
                    if first_touch is None and (t in line_prev or t in harv_prev or (b is not None and b["team"] == us and b["kind"] != "core")):
                        first_touch = r
                else:
                    ours_att.append(r)
            elif k == "fire":
                t = (e[6], e[7])
                if e[2] == them:
                    hits.setdefault(t, []).append((r, "spike" if e[3] == "spike" else "turret"))
                    if first_touch is None and (t in line_prev or t in harv_prev):
                        first_touch = r
            elif k == "heal" and e[3] == us:
                t = (e[6], e[7])
                if cheb_block(t, core) > 0:
                    ours_heal.append(r)
            elif k == "place":
                p = (e[5], e[6])
                if e[3] == us and e[4] in ("spike", "gunner", "sentinel"):
                    ours_tur.append(r)
                if e[3] == them and e[4] != "builder_bot" and first_touch is None:
                    if cheb_block(p, core) <= 1 or any(max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 1 for q in line_prev | harv_prev):
                        first_touch = r
            elif k == "remove" and e[3] == us and e[4] in BELTS + ("harvester",) and r < fire:
                t = (e[5], e[6])
                if (e[2] in dmg or e[2] in dmg_prev) and (t in line_prev or t in harv_prev):
                    line_kills += 1
                    if cut is None and r >= 1 and conn[r] < conn[r - 1]:
                        means = sorted(set(m for (rr_, m) in hits.get(t, []) if r - 5 <= rr_ <= r))
                        cut = {"r": r, "tile": list(t), "d_core": cheb_block(t, core), "means": means, "kind": e[4],
                               "conn_before": conn[r - 1], "conn_after": conn[r], "replaced": None}
        if cut is not None and cut["replaced"] is None and r <= cut["r"] + 10:
            b = st.bld.get(tuple(cut["tile"]))
            if b is not None and b["team"] == them:
                cut["replaced"] = b["kind"]
        if r < fire:
            n = sum(1 for t in ent if t in st.bld and st.bld[t]["team"] == them)
            if n > ent_max:
                ent_max = n
            if n >= 2 and ent_first2 is None:
                ent_first2 = r
        g_ = G.flow_graph(st, us)
        reach = G._reach_core(g_)
        line_prev = set(p for p, k in g_["nodes"].items() if k in BELTS and p in reach)
        harv_prev = set(p for p, k in g_["nodes"].items() if k == "harvester" and p in reach)
        dmg_prev = dmg
    N = len(conn)
    dead = N
    while dead > 0 and conn[dead - 1] == 0:
        dead -= 1
    starved = (N - dead) >= 30
    pr = plan.plan_rows(g)
    stall = sum(1 for o in pr if o["why"] in ("ti/cands", "ti<gate"))
    if ms["place"] is not None:
        pend = "PLACE/FIRE"
    elif ms["go"] is not None:
        pend = "GO, no PLACE"
    elif ms["stock60"] is not None:
        pend = "stock60, no GO"
    else:
        pend = "no stock60"
    ans = None
    if cut is not None:
        a0 = first_touch if first_touch is not None and first_touch <= cut["r"] else cut["r"]
        ans = {"attacks": sum(1 for x in ours_att if a0 <= x <= cut["r"]), "turrets": sum(1 for x in ours_tur if a0 <= x <= cut["r"]),
               "heals": sum(1 for x in ours_heal if a0 <= x <= cut["r"]), "from": a0}
    try:
        tags = [t["tag"] for t in losstag.analyze(path, us, "v3")["tags"]]
    except Exception as e:  # noqa: BLE001
        tags = ["ERROR %s" % type(e).__name__]
    return {"gid": g["gid"], "opponent": g["opponent"], "map": g["map"], "won": g["won"], "win_condition": g["win_condition"],
            "turns": N, "milestones": ms, "cut": cut, "first_touch": first_touch, "answers": ans,
            "no_answer": bool(cut) and ans["attacks"] + ans["turrets"] + ans["heals"] == 0,
            "line_kills_before_fire": line_kills, "entrance_max": ent_max, "entrance_first2": ent_first2,
            "starved": starved, "dead_from": dead if starved else None, "stall_ti": stall, "plan_end": pend, "tags": tags}


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0)


def table(title, rows):
    n = len(rows)
    if not n:
        print("%s: 0 games" % title)
        return
    hc = [x for x in rows if x["cut"]]
    print("%s: %d games" % (title, n))
    print("   HOME_CUT %d (%.0f%%): by spike %d, by builder %d, by turret %d, means not found %d; killed tile replaced by an enemy building within 10 rounds %d" % (
        len(hc), 100.0 * len(hc) / n, sum(1 for x in hc if "spike" in x["cut"]["means"]), sum(1 for x in hc if "builder" in x["cut"]["means"]),
        sum(1 for x in hc if "turret" in x["cut"]["means"]), sum(1 for x in hc if not x["cut"]["means"]), sum(1 for x in hc if x["cut"]["replaced"])))
    if hc:
        print("      cut round median %s (min %d, max %d); distance of the killed tile to our core block: median %s, <= 4 in %d, <= 8 in %d" % (
            med([x["cut"]["r"] for x in hc]), min(x["cut"]["r"] for x in hc), max(x["cut"]["r"] for x in hc), med([x["cut"]["d_core"] for x in hc]),
            sum(1 for x in hc if x["cut"]["d_core"] <= 4), sum(1 for x in hc if x["cut"]["d_core"] <= 8)))
        print("      cut before stock60 (or stock60 never) %d, before GO (or GO never) %d; NO_ANSWER %d of %d; with an answer: attacks in %d, turrets in %d, heals in %d" % (
            sum(1 for x in hc if x["milestones"]["stock60"] is None or x["cut"]["r"] < x["milestones"]["stock60"]),
            sum(1 for x in hc if x["milestones"]["go"] is None or x["cut"]["r"] < x["milestones"]["go"]),
            sum(1 for x in hc if x["no_answer"]), len(hc), sum(1 for x in hc if x["answers"]["attacks"]), sum(1 for x in hc if x["answers"]["turrets"]),
            sum(1 for x in hc if x["answers"]["heals"])))
    print("   STARVED %d (%.0f%%); HOME_CUT and STARVED %d; ENTRANCE_BLOCKED (>= 2) %d, RING_CLOSED (>= 6) %d; TI_STALL (>= 50 rounds) %d" % (
        sum(1 for x in rows if x["starved"]), 100.0 * sum(1 for x in rows if x["starved"]) / n, sum(1 for x in hc if x["starved"]),
        sum(1 for x in rows if x["entrance_max"] >= 2), sum(1 for x in rows if x["entrance_max"] >= 6), sum(1 for x in rows if x["stall_ti"] >= 50)))
    pe = {}
    for x in rows:
        pe[x["plan_end"]] = pe.get(x["plan_end"], 0) + 1
    print("   plan ended at: %s" % ", ".join("%s %d" % kv for kv in sorted(pe.items())))
    print("   any of HOME_CUT / ENTRANCE_BLOCKED / TI_STALL: %d; none of the three: %d" % (
        sum(1 for x in rows if x["cut"] or x["entrance_max"] >= 2 or x["stall_ti"] >= 50),
        sum(1 for x in rows if not (x["cut"] or x["entrance_max"] >= 2 or x["stall_ti"] >= 50))))


def main():
    sel = {g["gid"]: g["label"] for g in rr.selection()}
    games = [g for g in rr.band_games() if g["map"] != rr.ECO_MAP and not g["held_out"]]
    with mp.Pool(2) as pool:
        res = pool.map(one, games, chunksize=2)
    bad = [x for x in res if "refused" in x]
    res = [x for x in res if "refused" not in x]
    for x in res:
        x["selected"] = sel.get(x["gid"])
    with open(os.path.join(rr.HERE, "detect.jsonl"), "w") as fh:
        for x in res:
            fh.write(json.dumps(x, sort_keys=True) + "\n")
    print("games %d (refused %d)" % (len(res), len(bad)))
    weak = [x for x in res if x["opponent"] in rr.WEAK4]
    L = [x for x in weak if not x["won"]]
    table("A. weak-four LOSSES, all", L)
    table("A'. weak-four LOSSES not among the 6 read games (the detector was written from those 6)", [x for x in L if not x["selected"]])
    for o in rr.WEAK4:
        table("   %s losses" % o, [x for x in L if x["opponent"] == o])
    table("B. weak-four WINS", [x for x in weak if x["won"]])
    oth = [x for x in res if x["opponent"] not in rr.WEAK4]
    table("C. 5m + Leviathan WINS", [x for x in oth if x["won"]])
    table("C'. 5m + Leviathan LOSSES", [x for x in oth if not x["won"]])
    print("D. the six loss tags on the weak-four losses, and the detectors inside each tag (a loss can carry several tags)")
    tg = {}
    for x in L:
        for t in x["tags"] or ["(no tag)"]:
            tg.setdefault(t, []).append(x)
        if not x["tags"]:
            pass
    for t, xs in sorted(tg.items(), key=lambda kv: -len(kv[1])):
        print("   %-15s %3d losses: HOME_CUT %3d (spike %d, builder %d), NO_ANSWER %3d, STARVED %3d, ENTRANCE_BLOCKED %3d, TI_STALL %3d" % (
            t, len(xs), sum(1 for x in xs if x["cut"]), sum(1 for x in xs if x["cut"] and "spike" in x["cut"]["means"]),
            sum(1 for x in xs if x["cut"] and "builder" in x["cut"]["means"]), sum(1 for x in xs if x["no_answer"]),
            sum(1 for x in xs if x["starved"]), sum(1 for x in xs if x["entrance_max"] >= 2), sum(1 for x in xs if x["stall_ti"] >= 50)))
    combos = {}
    for x in L:
        k = " + ".join(sorted(x["tags"])) or "(no tag)"
        combos.setdefault(k, []).append(x)
    print("   tag sets:")
    for k, xs in sorted(combos.items(), key=lambda kv: -len(kv[1])):
        print("      %-45s %3d losses, HOME_CUT %3d, STARVED %3d" % (k, len(xs), sum(1 for x in xs if x["cut"]), sum(1 for x in xs if x["starved"])))
    print("E. the 8 read games")
    for x in sorted((x for x in res if x["selected"]), key=lambda x: x["selected"]):
        c = x["cut"]
        print("   %s %-22s %-8s %s | tags %s | HOME_CUT %s | first_touch %s | answers %s | entrance max %d | starved from %s | stall_ti %d | plan %s" % (
            x["selected"], x["opponent"], x["map"], "W" if x["won"] else "L", ",".join(x["tags"]) or "-",
            "r%d %s d_core %d by %s conn %d->%d replaced %s" % (c["r"], tuple(c["tile"]), c["d_core"], "+".join(c["means"]) or "?", c["conn_before"], c["conn_after"], c["replaced"]) if c else "no",
            x["first_touch"], x["answers"], x["entrance_max"], x["dead_from"], x["stall_ti"], x["plan_end"]))


if __name__ == "__main__":
    main()
