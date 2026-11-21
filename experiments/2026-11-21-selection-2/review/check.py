#!/usr/bin/env python3
"""Reviewer's own counts for docs/selection-argument-2.md (first-round outside review; no server action, no local game).

  python3 -I experiments/2026-11-21-selection-2/review/check.py > experiments/2026-11-21-selection-2/review/check.txt

Same game list as the argument (scene_server.games(): 44 v10 + 210 v4d band games); every replay goes through rr.open_game
(holdout.py Holdout.why + graphfeat.refuse_holdout) and the sealed maps are refused again here. Definitions (fixed before the
first run):
  A  D1 per round, GO..end: every failing PLACE condition, not the first one (plan.plan_rows reports only the first that
     applies, arrival before stock before titanium; bots/v10/strike.py:126-128).
  B  salvo.first, static counterfactual (everything else held fixed): first GO round r >= first arrival with stock >= 140 and
     titanium >= min(420, need_ti) (the PLACE condition with the arrival clause reduced to "someone arrived"). Rounds saved =
     actual PLACE (or end) - that round. Window rounds (ready -> PLACE/end) split by the full failing set.
  C  spawn deaths: builders of ours that never left the birth tile and were removed before the last round. Split by
     hp at removal (<= 0: killed; > 0: removed with hp left = destroyed by us / culled), live enemy spike within Chebyshev 1
     at birth, and at the removal round.
  D  salvo.reserve exposure: on combat maps, the rounds with stock >= 60 and phase in PREP/GO/PLACE ("funded", argument 5.2),
     and inside them our harvesters placed on titanium ore and our builders placed (spawns). Per won / lost game.
  E  oresund / inari: any round with phase >= 1 (would mean StrikeCtl was on there).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for d in ("2026-11-20-replay-reading", "2026-11-21-v10-local", "2026-11-21-v10-server"):
    sys.path.insert(0, os.path.join(ROOT, "experiments", d))
import plan  # noqa: E402
import rr  # noqa: E402
import scene_server  # noqa: E402

decode = rr.decode
D1 = "f0ee82b7-106d-40bb-8eff-ec0aa0b92d16_1"
ECO = ("oresund", "inari")


def med(v):
    v = sorted(x for x in v if x is not None)
    return None if not v else v[len(v) // 2]


def fails(x):
    f = []
    if x["arrived"] == 0:
        f.append("noarr")
    elif x["arrived"] < x["squad"]:
        f.append("partial")      # not all arrived (the wait applies only within arrive_wait; recorded separately)
    if x["stock"] < 140:
        f.append("volt")
    if x["ti"] < min(420, x["need_ti"]):
        f.append("ti")
    return f


def one(g):
    if g["map"] in scene_server.SEALED:
        return None
    try:
        path = rr.open_game(g)
    except rr.Refused:
        return None
    us = g["us"]
    them = "B" if us == "A" else "A"
    rows = plan.plan_rows(g)
    D = decode.decode(path, with_entities=True)
    o = {"gid": g["gid"] if "gid" in g else "%s_%s" % (g["match_id"], g["n"]), "opp": g["opponent"], "map": g["map"],
         "won": g["won"], "ver": g["version"], "end": len(rows) - 1}
    o["eco_go"] = any(x["phase"] is not None and x["phase"] >= 1 for x in rows) if g["map"] in ECO else None
    # A
    if o["gid"] == D1:
        go = next(x["r"] for x in rows if x["phase"] == 1)
        o["d1"] = [(x["r"], x["phase"], x["squad"], x["arrived"], x["stock"], x["ti"], x["need_ti"], x["why"], fails(x))
                   for x in rows[go:]]
    # B
    go = next((x["r"] for x in rows if x["phase"] == 1), None)
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    o["go"], o["place"] = go, pl
    if go is not None and g["map"] not in ECO:
        end = pl if pl is not None else len(rows)
        seg = [x for x in rows[go:end] if x["phase"] == 1]
        a0 = next((x["r"] for x in seg if x["arrived"] > 0), None)
        cf = next((x["r"] for x in seg if x["arrived"] > 0 and x["stock"] >= 140 and x["ti"] >= min(420, x["need_ti"])), None)
        o["first_arr"], o["cf"] = a0, cf
        o["saved"] = None if cf is None else end - cf
        rd = next((k for k, x in enumerate(seg) if x["stock"] >= 140 and x["arrived"] > 0), None)
        sp = {}
        if rd is not None:
            for x in seg[rd:]:
                k = "+".join(fails(x)) or "none"
                sp[k] = sp.get(k, 0) + 1
        o["window_sets"] = sp
        o["ready"] = None if rd is None else seg[rd]["r"]
        # arrived count and squad at PLACE
        if pl is not None:
            o["arr_at_place"] = (rows[pl - 1]["arrived"], rows[pl - 1]["squad"])
        fire = next((x["r"] for x in rows if x["phase"] == 3), None)
        o["fire"] = fire
    # C
    spikes = [lf for lf in D["lifetimes"] if lf["team"] == them and lf["kind"] == "spike"]

    def live_spike(x, y, r):
        return any(s["born"] <= r and (s["died"] is None or s["died"] > r) and abs(s["x"] - x) <= 1 and abs(s["y"] - y) <= 1
                   for s in spikes)
    c = {"n": 0, "killed": 0, "hp_left": 0, "spk_birth": 0, "spk_birth_killed": 0, "spk_death_killed": 0, "life": []}
    for lf in D["lifetimes"]:
        if lf["team"] != us or lf["kind"] != "builder_bot" or lf["died"] is None:
            continue
        p = lf.get("path") or []
        if any((q[1], q[2]) != (lf["x"], lf["y"]) for q in p):
            continue
        if lf["died"] >= len(rows) - 1:
            continue
        c["n"] += 1
        killed = lf.get("hp_last", lf.get("hp0", 40)) <= 0
        c["killed"] += killed
        c["hp_left"] += (not killed)
        sb = live_spike(lf["x"], lf["y"], lf["born"])
        c["spk_birth"] += sb
        c["spk_birth_killed"] += sb and killed
        c["spk_death_killed"] += killed and live_spike(lf["x"], lf["y"], lf["died"] - 1)
        if killed:
            c["life"].append(lf["died"] - lf["born"])
    o["spawn"] = c
    # D
    if g["map"] not in ECO:
        rows_by_r = {x["r"]: x for x in rows}

        def funded(r):
            x = rows_by_r.get(r)
            return x is not None and x["phase"] is not None and x["phase"] <= 2 and x["stock"] >= 60
        T = D["header"]["rows"]

        def ore(x, y):
            try:
                return T[y][x]
            except Exception:
                return "?"
        nf = sum(1 for x in rows if funded(x["r"]))
        npre = sum(1 for x in rows if funded(x["r"]) and x["phase"] == 0)
        h_ti = [e for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "harvester" and ore(e[5], e[6]) == "2"]
        b_sp = [e for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "builder_bot"]
        o["fund"] = {"rounds": nf, "prep_rounds": npre,
                     "h_ti_in": sum(1 for e in h_ti if funded(e[0])), "h_ti_all": len(h_ti),
                     "b_in": sum(1 for e in b_sp if funded(e[0])), "b_all": len(b_sp),
                     "h_ti_in_pre_go": sum(1 for e in h_ti if funded(e[0]) and rows_by_r[e[0]]["phase"] == 0)}
    return o


def argument_set():
    """The v10 games the argument read: the candidate entries of ops/deep_queue.jsonl at commit 21612c4 (the argument's
    commit). Games queued later (e5d37e3) are reported apart (section F)."""
    import json
    import subprocess
    txt = subprocess.run(["git", "-C", ROOT, "show", "21612c4:ops/deep_queue.jsonl"], capture_output=True, text=True,
                         check=True).stdout
    out = set()
    for l in txt.splitlines():
        if l.strip():
            q = json.loads(l)
            if q.get("reason") == "candidate" and q.get("our_version") == 9:
                out.add("%s_%s" % (q["match_id"], q["game"]))
    return out


def main():
    import multiprocessing as mp
    gs = scene_server.games()
    with mp.Pool(2) as pool:
        allres = [o for o in pool.map(one, gs) if o is not None]
    old = argument_set()
    res = [o for o in allres if o["ver"] == 5 or o["gid"] in old]
    new = [o for o in allres if o["ver"] == 9 and o["gid"] not in old]
    print("games read %d of %d; the argument's set %d (v10 %d, v4d %d); v10 games queued after 21612c4: %d" % (
        len(allres), len(gs), len(res), sum(1 for o in res if o["ver"] == 9), sum(1 for o in res if o["ver"] == 5), len(new)))
    # A
    d = next(o for o in res if o["gid"] == D1)
    print("\n== A  D1 (Flotte senja, v10) per round from GO: r phase squad arrived stock Ti need_ti plan.why | all failing")
    for t in d["d1"]:
        print("   r%-3d ph %s sq %d arr %d stock %3d Ti %3d need %5.1f gate %5.1f  %-12s | %s" % (
            t[0], t[1], t[2], t[3], t[4], t[5], t[6], min(420, t[6]), t[7], ",".join(t[8]) or "-"))
    # B
    print("\n== B  salvo.first static counterfactual (combat maps, games with a GO)")
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver and o.get("go") is not None and o["map"] not in ECO]
        for lab, S in (("won", [o for o in R if o["won"]]), ("lost", [o for o in R if not o["won"]]), ("all", R)):
            sv = [o["saved"] for o in S if o.get("saved") is not None]
            tot = {}
            for o in S:
                for k, v in o.get("window_sets", {}).items():
                    tot[k] = tot.get(k, 0) + v
            print("  %s %-4s GO games %3d | cf PLACE exists %3d | rounds saved median %s, >=10 in %d, >=20 in %d, 0 in %d | "
                  "window rounds by full failing set %s" % (name, lab, len(S), len(sv), med(sv), sum(1 for s in sv if s >= 10),
                                                             sum(1 for s in sv if s >= 20), sum(1 for s in sv if s == 0),
                                                             sorted(tot.items(), key=lambda kv: -kv[1])))
        for op in sorted(set(o["opp"] for o in R)):
            S = [o for o in R if o["opp"] == op]
            sv = [o["saved"] for o in S if o.get("saved") is not None]
            print("     %-14s GO %2d won %2d | saved median %s (won: %s; lost: %s) | PLACE with all arrived %d of %d PLACEs" % (
                op[:14], len(S), sum(o["won"] for o in S), med(sv),
                med([o["saved"] for o in S if o["won"] and o.get("saved") is not None]),
                med([o["saved"] for o in S if not o["won"] and o.get("saved") is not None]),
                sum(1 for o in S if o.get("arr_at_place") and o["arr_at_place"][0] >= o["arr_at_place"][1]),
                sum(1 for o in S if o.get("arr_at_place"))))
    # C
    print("\n== C  builders that never left the birth tile and were removed before the last round")
    for ver, name in ((9, "v10"), (5, "v4d")):
        for op in sorted(set(o["opp"] for o in res if o["ver"] == ver)):
            S = [o for o in res if o["ver"] == ver and o["opp"] == op]
            c = {k: sum(o["spawn"][k] for o in S) for k in ("n", "killed", "hp_left", "spk_birth", "spk_birth_killed",
                                                             "spk_death_killed")}
            if c["n"] == 0:
                continue
            life = [x for o in S for x in o["spawn"]["life"]]
            per = [(o["map"], o["spawn"]["n"], o["spawn"]["spk_birth_killed"]) for o in S if o["spawn"]["n"]]
            print("  %s %-14s %s | killed: rounds alive median %s max %s | per game %s" % (
                name, op[:14], c, med(life), max(life) if life else None, per))
    # D
    print("\n== D  salvo.reserve exposure: combat-map rounds with stock >= 60 and phase <= PLACE, and what we built in them")
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver and "fund" in o]
        for op in sorted(set(o["opp"] for o in R)) + ["ALL"]:
            for lab in ("won", "lost"):
                S = [o for o in R if (op == "ALL" or o["opp"] == op) and o["won"] == (lab == "won")]
                if not S:
                    continue
                f = [o["fund"] for o in S]
                print("  %s %-14s %-4s games %3d | funded rounds median %s (of which PREP median %s) | Ti harvesters placed "
                      "while funded: total %d of %d (in PREP %d), per game median %s | builders spawned while funded: %d of %d" % (
                          name, op[:14], lab, len(S), med([x["rounds"] for x in f]), med([x["prep_rounds"] for x in f]),
                          sum(x["h_ti_in"] for x in f), sum(x["h_ti_all"] for x in f), sum(x["h_ti_in_pre_go"] for x in f),
                          med([x["h_ti_in"] for x in f]), sum(x["b_in"] for x in f), sum(x["b_all"] for x in f)))
    # F
    print("\n== F  v10 games queued after the argument (not read by it): opponent map result | salvo.first saved | spawn deaths")
    for o in sorted(new, key=lambda o: (o["opp"], o["map"])):
        print("  %-14s %-9s %s | GO %s PLACE %s saved %s | spawn deaths %d (spike at birth, killed %d)" % (
            o["opp"][:14], o["map"], "W" if o["won"] else "L", o.get("go"), o.get("place"), o.get("saved"),
            o["spawn"]["n"], o["spawn"]["spk_birth_killed"]))
    # E
    print("\n== E  economy maps: games with any round in phase >= 1")
    for ver, name in ((9, "v10"), (5, "v4d")):
        S = [o for o in res if o["ver"] == ver and o["map"] in ECO]
        print("  %s eco games %d, with phase >= 1: %d, won %d" % (name, len(S), sum(1 for o in S if o["eco_go"]),
                                                                 sum(o["won"] for o in S)))


if __name__ == "__main__":
    main()
