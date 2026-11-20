#!/usr/bin/env python3
"""Counts for docs/selection-argument-2.md (written before v11 exists; no server action, no local game).

  python3 -I experiments/2026-11-21-selection-2/calc.py > experiments/2026-11-21-selection-2/calc.txt

Games: scene_server.games() = the 44 v10 (server version 9) candidate games and the 210 v4d (version 5) band games against
the same opponent submissions. Every replay goes through rr.open_game (holdout.py Holdout.why + graphfeat.refuse_holdout);
sealed maps are refused again here. Definitions (fixed before the first run):
  A  gate   plan.plan_rows (experiments/2026-11-20-replay-reading/plan.py): blocking reason per round. Per game with a GO:
            first GO round, first PLACE round, GO-phase rounds by reason up to the first PLACE (or the end); titanium,
            scale, need_ti (model: standing entities, plan.py header) at the first round stock >= 140 in GO ("ready") and at
            PLACE; our titanium spent in between = collected gain + passive (not separable: reported as
            ti_at_place - ti_at_ready and the number of our buildings/builders placed in between).
  B  siege  enemy sentinels placed within squared distance 32 (sentinel attack r^2, doc:1706) of a core tile of ours.
            Per game: round of the first, number placed, our phase then (store head), our core's death round, shots on
            our core, our heals on the core, our gunners placed after the first.
  C  spawn  a builder of ours whose whole path stays on its birth tile (never moved) and that died by damage: count,
            and whether a live enemy spike stood within Chebyshev 1 of that tile at birth.
  D  idle   our titanium at the last round, departures (phase ever >= 1), builders alive at r200 (ours, theirs).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-server"))
import plan  # noqa: E402
import rr  # noqa: E402
import scene_server  # noqa: E402

decode = rr.decode
SEALED = scene_server.SEALED


def med(v):
    v = sorted(v)
    return None if not v else v[len(v) // 2]


def one(g):
    if g["map"] in SEALED:
        return None
    try:
        path = rr.open_game(g)
    except rr.Refused:
        return None
    us = g["us"]
    them = "B" if us == "A" else "A"
    rows = plan.plan_rows(g)
    D = decode.decode(path, with_entities=True)
    core = next(c for c in D["header"]["cores"] if c["team"] == us)
    cx, cy = core["pos"]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
    o = {"gid": g["gid"] if "gid" in g else "%s_%s" % (g["match_id"], g["n"]), "opp": g["opponent"], "map": g["map"],
         "won": g["won"], "ver": g["version"], "end": len(rows) - 1, "wc": g.get("win_condition")}
    # A gate
    go = next((x["r"] for x in rows if x["phase"] == 1), None)
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    o["go"], o["place"] = go, pl
    if go is not None:
        end = pl if pl is not None else len(rows)
        seg = [x for x in rows[go:end] if x["phase"] == 1]
        why = {}
        for x in seg:
            why[x["why"]] = why.get(x["why"], 0) + 1
        o["why"] = why
        rdy = next((x for x in seg if x["stock"] >= 140 and x["arrived"] > 0), None)
        if rdy is not None:
            last = rows[end - 1]
            o["ready"] = {"r": rdy["r"], "ti": rdy["ti"], "need": rdy["need_ti"], "scale": rdy["scale"],
                          "ti_end": last["ti"], "need_end": last["need_ti"], "scale_end": last["scale"], "r_end": last["r"]}
            n_b = sum(1 for e in D["events"] if e[1] == "place" and e[3] == us and rdy["r"] <= e[0] < end
                      and e[4] not in ("sentinel",))
            o["ready"]["placed_between"] = n_b
    # B siege
    sent = [e for e in D["events"] if e[1] == "place" and e[3] == them and e[4] == "sentinel"
            and min((e[5] - a) ** 2 + (e[6] - b) ** 2 for a, b in fp) <= 32]
    if sent:
        r0 = sent[0][0]
        ph = rows[r0]["phase"] if r0 < len(rows) else None
        hp = [row[us]["core_hp"] for row in D["rounds"]]
        dead = next((r for r, h in enumerate(hp) if h <= 0), None)
        heals = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == us and (e[6], e[7]) in fp and e[0] >= r0)
        guns = sum(1 for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "gunner" and e[0] >= r0)
        n10 = sum(1 for e in sent if e[0] <= r0 + 10)
        o["siege"] = {"r0": r0, "n": len(sent), "n10": n10, "phase": ph, "dead": dead, "heals": heals, "gunners": guns,
                      "stock": rows[r0]["stock"], "ti": rows[r0]["ti"], "arrived": rows[r0]["arrived"],
                      "them_ti_before": D["rounds"][max(0, r0 - 1)][them]["titanium"]}
    # C spawn deaths
    spikes = [lf for lf in D["lifetimes"] if lf["team"] == them and lf["kind"] == "spike"]
    nd = ns = 0
    for lf in D["lifetimes"]:
        if lf["team"] != us or lf["kind"] != "builder_bot" or lf["died"] is None:
            continue
        p = lf.get("path") or []
        if any((q[1], q[2]) != (lf["x"], lf["y"]) for q in p):
            continue
        if lf["died"] >= len(rows) - 1:
            continue
        nd += 1
        if any(s["born"] <= lf["born"] and (s["died"] is None or s["died"] > lf["born"])
               and abs(s["x"] - lf["x"]) <= 1 and abs(s["y"] - lf["y"]) <= 1 for s in spikes):
            ns += 1
    o["spawn_dead"], o["spawn_dead_spiked"] = nd, ns
    # D idle
    o["ti_last"] = rows[-1]["ti"]
    r200 = min(200, len(D["rounds"]) - 1)
    o["bb"] = (D["rounds"][r200][us]["kinds"].get("builder_bot", 0), D["rounds"][r200][them]["kinds"].get("builder_bot", 0))
    return o


def main():
    import multiprocessing as mp
    gs = scene_server.games()
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, gs) if o is not None]
    print("games read %d of %d (v10 %d, v4d %d)" % (len(res), len(gs), sum(1 for o in res if o["ver"] == 9),
                                                   sum(1 for o in res if o["ver"] == 5)))
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver and o["map"] not in ("oresund", "inari")]
        print("\n==== %s combat games %d" % (name, len(R)))
        print("== A gate: GO -> PLACE")
        opps = sorted(set(o["opp"] for o in R))
        for op in opps + ["ALL"]:
            S = [o for o in R if op == "ALL" or o["opp"] == op]
            G = [o for o in S if o["go"] is not None]
            P = [o for o in G if o["place"] is not None]
            tot = {}
            for o in G:
                for k, v in o["why"].items():
                    tot[k] = tot.get(k, 0) + v
            rd = [o for o in G if "ready" in o]
            wait = [o["ready"]["r_end"] - o["ready"]["r"] + 1 for o in rd]
            w10 = [o for o in rd if o["ready"]["r_end"] - o["ready"]["r"] + 1 >= 10]
            print("  %-12s games %3d won %3d | GO %3d PLACE %3d | GO-phase rounds by reason %s" % (
                op[:12], len(S), sum(o["won"] for o in S), len(G), len(P), sorted(tot.items())))
            print("  %-12s   ready (stock>=140, someone arrived) in GO: %d games; rounds from ready to PLACE/end: median %s, >=10 in %d "
                  "(of those: won %d, PLACE reached %d); in those: titanium at ready median %s, need_ti median %s -> at end %s, "
                  "scale %s -> %s, our placements between median %s" % (
                      "", len(rd), med(wait), len(w10), sum(o["won"] for o in w10), sum(1 for o in w10 if o["place"] is not None),
                      med([o["ready"]["ti"] for o in w10]), med([o["ready"]["need"] for o in w10]),
                      med([o["ready"]["need_end"] for o in w10]), med([o["ready"]["scale"] for o in w10]),
                      med([o["ready"]["scale_end"] for o in w10]), med([o["ready"]["placed_between"] for o in w10])))
        print("== B siege: enemy sentinels within r^2 32 of our core")
        for op in opps + ["ALL"]:
            S = [o for o in R if op == "ALL" or o["opp"] == op]
            Z = [o for o in S if "siege" in o]
            Z4 = [o for o in Z if o["siege"]["n10"] >= 4]
            print("  %-12s games %3d | with a siege sentinel %3d (won %d) | >=4 within 10 rounds %3d (won %d): first round median %s, "
                  "our core dead in %d (median rounds after first %s), our phase then %s, our stock>=140 then %d, heals on core median %s, "
                  "gunners after median %s, their titanium the round before median %s" % (
                      op[:12], len(S), len(Z), sum(o["won"] for o in Z), len(Z4), sum(o["won"] for o in Z4),
                      med([o["siege"]["r0"] for o in Z4]), sum(1 for o in Z4 if o["siege"]["dead"] is not None),
                      med([o["siege"]["dead"] - o["siege"]["r0"] for o in Z4 if o["siege"]["dead"] is not None]),
                      sorted((p, sum(1 for o in Z4 if o["siege"]["phase"] == p)) for p in set(o["siege"]["phase"] for o in Z4)),
                      sum(1 for o in Z4 if o["siege"]["stock"] >= 140), med([o["siege"]["heals"] for o in Z4]),
                      med([o["siege"]["gunners"] for o in Z4]), med([o["siege"]["them_ti_before"] for o in Z4])))
        if ver == 9:
            for o in R:
                if "siege" in o and o["siege"]["n10"] >= 4:
                    print("     ", o["opp"][:10], o["map"], "W" if o["won"] else "L", "end", o["end"], "go", o["go"], "place", o["place"], o["siege"])
        print("== C builders of ours that died without ever leaving the birth tile")
        for op in opps + ["ALL"]:
            S = [o for o in R if op == "ALL" or o["opp"] == op]
            print("  %-12s games %3d | games with one %3d | builders %4d, of which with a live enemy spike within 1 at birth %4d | max in a game %s" % (
                op[:12], len(S), sum(1 for o in S if o["spawn_dead"]), sum(o["spawn_dead"] for o in S),
                sum(o["spawn_dead_spiked"] for o in S), max([o["spawn_dead"] for o in S] or [0])))
        print("== D idle titanium: lost games that reached r999 or never departed")
        for op in opps + ["ALL"]:
            S = [o for o in R if (op == "ALL" or o["opp"] == op) and not o["won"]]
            N = [o for o in S if o["go"] is None]
            print("  %-12s lost %3d | never departed %3d: titanium at the end median %s, >= 1000 in %d; builders at r200 (ours, theirs) median %s" % (
                op[:12], len(S), len(N), med([o["ti_last"] for o in N]), sum(1 for o in N if o["ti_last"] >= 1000),
                (med([o["bb"][0] for o in N]), med([o["bb"][1] for o in N]))))
    print("EXIT 0" if False else "")


if __name__ == "__main__":
    main()
