#!/usr/bin/env python3
"""Selection argument 6: tables from scan6_games.jsonl (no replay is opened here). Definitions: scan6.py docstring.
Populations: band = the band set of ops/gauntlets.json; top8 = ranks 1-8 of loop/ladder/20261121T233325Z-ladder.json.
Pantheon rows appear in both (the 36 games listed twice are counted once in each population). "now" = our v11 or v4d
games (the current policy), "old" = earlier versions.
Triggers (when a counter-raid would start; each is a rule, not a fitted number):
  TOUCH    an enemy spike touches our line (t0)
  DRY      TOUCH and our connected harvesters are 0 at some round >= t0 (first such round = dry)
  DRYPRE   DRY and no squad of ours had left yet (go is None or dry < go)
  D12      TOUCH and our connected harvesters have been 0 for 12 rounds in a row (d12 = the round this is known; 12 = the
           rounds a spike needs at most to remove a harvester in its reach, so a line that was only being built is not counted)
  D12PRE   D12 and no squad of ours had left yet (go is None or d12 < go)
  UNB      D12, our stock at d12 below strike.fire_volt = 140 (bots/v12/config.py:28) and our salvo has not fired: our finishing
           clock has no end in sight (a superset of D12PRE that adds the squads already out and stalled)
  D12U     D12 and our stock (ammo // 2 + voltium) at d12 is below strike.depart_volt = 60 (bots/v12/config.py:28): the salvo is not funded

  python3 -I experiments/2026-11-22-selection-6/tables6.py > experiments/2026-11-22-selection-6/tables6.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "scan6_games.jsonl"))]


def med(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    n = len(xs)
    v = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
    return ("%d" % v) if float(v).is_integer() else ("%.1f" % v)


def q3(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-/-/-"
    f = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]
    return "%s/%s/%s" % (f(0.25), f(0.5), f(0.75))


def trig(r, name):
    if name == "ALL":
        return True
    if r["t0"] is None:
        return False
    if name == "TOUCH":
        return True
    if name in ("D12", "D12PRE", "D12U", "UNB"):
        if r["d12"] is None:
            return False
        if name == "D12":
            return True
        if name == "D12PRE":
            return r["go"] is None or r["d12"] < r["go"]
        s = r["samples"].get("d12")
        if name == "UNB":
            return s is not None and s["stock"] < 140 and (r["fire"] is None or r["d12"] < r["fire"])
        return s is not None and s["stock"] < 60
    if r["dry"] is None:
        return False
    if name == "DRY":
        return True
    return r["go"] is None or r["dry"] < r["go"]


def tround(r, name):
    return r["t0"] if name == "TOUCH" else r["d12"] if name.startswith("D12") else r["dry"]


def pops():
    for pop in ("band", "top8"):
        rows = [r for r in R if r["pop"] == pop]
        yield pop, "all", rows
        yield pop, "now", [r for r in rows if r["tag"] in ("v11", "v4d")]


def wl(rows):
    return "%d (W %d L %d)" % (len(rows), sum(1 for r in rows if r["won"]), sum(1 for r in rows if not r["won"]))


def main():
    print("$ python3 -I experiments/2026-11-22-selection-6/tables6.py")
    print("rows %d: band %d, top8 %d (also in band %d)" % (len(R), sum(1 for r in R if r["pop"] == "band"), sum(1 for r in R if r["pop"] == "top8"),
                                                        sum(1 for r in R if r["also_band"])))
    for pop, sel, rows in pops():
        print("store layout (go and fire are read from our store, layout v3 only: rr.phases): %s/%s v3 %d of %d; with a departure %d, with a FIRE %d" % (
            pop, sel, sum(1 for r in rows if r["layout"] == "v3"), len(rows), sum(1 for r in rows if r["go"] is not None), sum(1 for r in rows if r["fire"] is not None)))
    print("\n== T1. games under each trigger: games (W, L)")
    TR = ("ALL", "TOUCH", "DRY", "DRYPRE", "D12", "D12PRE", "D12U", "UNB")
    print("%-5s %-4s %-22s | " % ("pop", "sel", "opponent") + " | ".join("%-17s" % t for t in TR))
    for pop, sel, rows in pops():
        opps = sorted(set(r["opp"] for r in rows))
        for opp in ["(all)"] + opps:
            rs = rows if opp == "(all)" else [r for r in rows if r["opp"] == opp]
            print("%-5s %-4s %-22s | " % (pop, sel, opp[:22]) + " | ".join("%-17s" % wl([r for r in rs if trig(r, t)]) for t in TR))
    print("\n== T2. won games a counter-raid would touch, by trigger (the games to protect)")
    for pop, sel, rows in pops():
        if sel != "all":
            continue
        for name in ("TOUCH", "DRY", "DRYPRE", "D12", "D12PRE", "D12U", "UNB"):
            ws = [r for r in rows if r["won"] and trig(r, name)]
            by = {}
            for r in ws:
                by[r["opp"]] = by.get(r["opp"], 0) + 1
            print("%s %-6s wins %3d: %s | now %d | by core kill %d | fire after trigger round %d | trigger after our fire %d" % (
                pop, name, len(ws), ", ".join("%s %d" % kv for kv in sorted(by.items(), key=lambda kv: -kv[1])),
                sum(1 for r in ws if r["tag"] in ("v11", "v4d")), sum(1 for r in ws if r["wc"] == "core_destroyed"),
                sum(1 for r in ws if r["fire"] is not None and r["fire"] > tround(r, name)),
                sum(1 for r in ws if r["fire"] is not None and r["fire"] <= tround(r, name))))
    print("-- each won game under DRY (the narrower triggers are subsets): pop opp map tag t0 dry go fire end wc | at dry: our Ti, stock, builders; their conn")
    seen = set()
    for r in sorted(R, key=lambda r: (r["pop"], r["opp"], r["gid"])):
        if not r["won"] or not trig(r, "DRY") or (r["pop"] == "top8" and r["also_band"]):
            continue
        s = r["samples"].get("dry", {})
        print("   %-5s %-22s %-9s %-4s t0 %-4s dry %-4s (was connected %s) d12 %-5s go %-5s fire %-5s end %-4d %-18s | Ti %-5s stock %-4s bots %-2s | conn %s | %s" % (
            r["pop"], r["opp"][:22], r["map"], r["tag"], r["t0"], r["dry"], r["dry_was"], r["d12"], r["go"], r["fire"], r["rounds"], r["wc"],
            s.get("ti", "-"), s.get("stock", "-"), s.get("ubots", "-"), s.get("conn", "-"),
            " ".join(t for t in ("DRYPRE", "D12", "D12PRE", "D12U", "UNB") if trig(r, t))))
    print("-- won games under TOUCH but not DRY: %s" % json.dumps({pop: sum(1 for r in R if r["pop"] == pop and r["won"] and trig(r, "TOUCH") and not trig(r, "DRY")) for pop in ("band", "top8")}))

    def exposure(label, rows, key):
        ss = [r["samples"][key] for r in rows if key in r["samples"]]
        n = len(ss)
        if not n:
            print("  %-30s n 0" % label)
            return
        live = [s for s in ss if s["conn"] >= 1]
        ex = [s for s in live if s.get("exp", 0) >= 1]
        bins = {}
        for s in ex:
            for k, v in s["exp_bins"].items():
                bins[k] = bins.get(k, 0) + v
        cutn = sum(s.get("cutting", 0) for s in live)
        covn = sum(s.get("cutting_cov", 0) for s in live)
        unr = sum(s.get("cutting_unreach", 0) for s in live)
        full = [s for s in ex if s["greedy"]["left"] == 0]
        print("  %-30s n %3d | their conn>=1 %3d (med conn %s, volt %s) | exposed cut tile %3d | 1 spike cuts med %s of med %s harvesters; cuts all in %d | greedy to 0: possible %d, k %s | cutting tiles %d: covered %d, unreachable %d | exposed by d: %s" % (
            label, n, len(live), med([s["conn"] for s in live]), med([s["conn_v"] for s in live]), len(ex),
            med([s["best_exp"]["cut"] for s in ex]), med([s["conn"] for s in ex]),
            sum(1 for s in ex if s["best_exp"]["cut"] == s["conn"]), len(full), q3([s["greedy"]["k"] for s in full]),
            cutn, covn, unr, " ".join("%s %d" % (k, bins.get(k, 0)) for k in ("d2", "d3-4", "d5-6", "d7+"))))
        print("  %-30s        walk to the nearest exposed tile: safe from core %s, any from core %s, safe from our nearest builder %s | to the best: %s / %s / %s | best tile d from their core %s, from ours %s" % (
            "", q3([s["near_exp"]["dc"] for s in ex]), q3([s["near_exp"]["dca"] for s in ex]), q3([s["near_exp"]["db"] for s in ex]),
            q3([s["best_exp"]["dc"] for s in ex]), q3([s["best_exp"]["dca"] for s in ex]), q3([s["best_exp"]["db"] for s in ex]),
            q3([s["best_exp"]["d"] for s in ex]), q3([s["best_exp"]["do"] for s in ex])))
        print("  %-30s        their cover: corner spike >=1 in %d, d2 fully covered in %d, any spike %d | d2 form: a cutting d2 tile exposed in %d (of %d with one), best d2 cut med %s | their turrets>=1 %d, exposed tile on a turret line (games) %d" % (
            "", sum(1 for s in ss if s["ecorner"] >= 1), sum(1 for s in ss if s["d2_tiles"] and s["d2_cov"] == s["d2_tiles"]),
            sum(1 for s in ss if s["espikes"] >= 1), sum(1 for s in live if s.get("d2_exp", 0) >= 1), sum(1 for s in live if s.get("d2_cutting", 0) >= 1),
            med([s["d2_best"] for s in live if s.get("d2_exp", 0) >= 1]), sum(1 for s in ss if s["eturrets"] >= 1), sum(1 for s in ex if s["exp_tur"] >= 1)))
        ru = [s for s in live if s.get("rule")]
        if live:
            def left_after(s, k):
                st_ = s["rule"]
                return st_[min(k, len(st_)) - 1]["left"]
            print("  %-30s        the design's tile rule [replay truth]: a rule tile in %d of %d | 1st spike cuts >= 1 harvester in %d, all in %d | after 2: all in %d | after 3: all in %d | harvesters left after 1/2/3 (med) %s/%s/%s of %s | 1st tile d %s, walk %s" % (
                "", len(ru), len(live), sum(1 for s in ru if s["rule"][0]["left"] < s["conn"]), sum(1 for s in ru if s["rule"][0]["left"] == 0),
                sum(1 for s in ru if left_after(s, 2) == 0), sum(1 for s in ru if left_after(s, 3) == 0),
                med([left_after(s, 1) for s in ru]), med([left_after(s, 2) for s in ru]), med([left_after(s, 3) for s in ru]), med([s["conn"] for s in ru]),
                q3([s["rule"][0]["d"] for s in ru]), q3([s["rule"][0]["dc"] for s in ru])))
        return ss

    print("\n== T3. the enemy's line when the trigger fires (t0 = TOUCH, dry = DRY), and at fixed rounds")
    for pop, sel, rows in pops():
        print("%s / %s" % (pop, sel))
        for key in ("t0", "dry", "d12", "r30", "r60", "r100", "r150"):
            exposure("%s all games" % key, rows, key)
        for key in ("t0", "dry", "d12"):
            exposure("%s lost games" % key, [r for r in rows if not r["won"]], key)
            exposure("%s won games" % key, [r for r in rows if r["won"]], key)
        exposure("d12 D12PRE games", [r for r in rows if trig(r, "D12PRE")], "d12")
        exposure("d12 UNB not D12PRE games", [r for r in rows if trig(r, "UNB") and not trig(r, "D12PRE")], "d12")
        if sel == "all":
            for opp in sorted(set(r["opp"] for r in rows)):
                exposure("d12 %s" % opp[:20], [r for r in rows if r["opp"] == opp], "d12")

    print("\n== T4. what we hold when D12 fires (lost games and won games)")
    for pop, sel, rows in pops():
        for won in (False, True):
            ss = [(r, r["samples"]["d12"]) for r in rows if r["won"] == won and "d12" in r["samples"]]
            if not ss:
                continue
            aff = sum(1 for r, s in ss if s["ti"] >= s["spike_cost"])
            aff40 = sum(1 for r, s in ss if r["ti_max_after_t0"] is not None and r["ti_max_after_t0"] >= s["spike_cost"])
            print("%s/%s %s n %3d | d12 round %s (d12 - t0 %s) | our Ti %s, spike cost [model] %s, scale %s; Ti >= cost at d12 %d, within 40 rounds of t0 %d | our builders %s | our stock %s (>= 60: %d, >= 140: %d) | their stock %s (>= 140: %d), their Ti %s, their builders %s" % (
                pop, sel, "won " if won else "lost", len(ss), q3([r["d12"] for r, s in ss]), q3([r["d12"] - r["t0"] for r, s in ss]),
                q3([s["ti"] for r, s in ss]), q3([s["spike_cost"] for r, s in ss]), q3([s["scale"] for r, s in ss]), aff, aff40,
                q3([s["ubots"] for r, s in ss]), q3([s["stock"] for r, s in ss]), sum(1 for r, s in ss if s["stock"] >= 60),
                sum(1 for r, s in ss if s["stock"] >= 140), q3([s["e_stock"] for r, s in ss]), sum(1 for r, s in ss if s["e_stock"] >= 140),
                q3([s["e_ti"] for r, s in ss]), q3([s["ebots"] for r, s in ss])))

    print("\n== T5. the clock: D12 fires at d12; a builder walks dc (safe walk from our core [model]) and builds in the next round;")
    print("   an unhealed conveyor in reach is gone at the 2nd strike, at most 8 rounds later (20 HP, 12 a strike, R-SPK-01)")
    for pop, sel, rows in pops():
        ss = [(r, r["samples"]["d12"]) for r in rows if not r["won"] and "d12" in r["samples"] and r["samples"]["d12"].get("exp", 0) >= 1]
        if not ss:
            continue
        arr = [r["d12"] + s["near_exp"]["dc"] + 1 for r, s in ss]
        left = [r["rounds"] - (a + 8) for (r, s), a in zip(ss, arr)]
        print("%s/%s lost, exposed at d12: n %3d | walk %s | first cut by round %s | rounds of game left after it %s; left > 0 in %d, > 50 in %d, > 200 in %d | game ended by core kill %d | their stock at d12 >= 140 in %d; their connected voltium harvesters >= 1 in %d | from our nearest builder instead: walk %s" % (
            pop, sel, len(ss), q3([s["near_exp"]["dc"] for r, s in ss]), q3([a + 8 for a in arr]), q3(left), sum(1 for x in left if x > 0), sum(1 for x in left if x > 50),
            sum(1 for x in left if x > 200), sum(1 for r, s in ss if r["wc"] == "core_destroyed"), sum(1 for r, s in ss if s["e_stock"] >= 140),
            sum(1 for r, s in ss if s["conn_v"] >= 1), q3([s["near_exp"]["db"] for r, s in ss])))

    print("\n== T6. our builders near the enemy line (visit = within Chebyshev 2 of a live enemy line tile)")
    for pop, sel, rows in pops():
        nb = sum(r["builders"]["n"] for r in rows)
        vis = sum(r["builders"]["visitors"] for r in rows)
        d20 = {}
        dth = {}
        for r in rows:
            for k, v in r["builders"]["visit_dead20"].items():
                d20[k] = d20.get(k, 0) + v
            for k, v in r["builders"]["deaths"].items():
                dth[k] = dth.get(k, 0) + v
        print("%s/%s games %d | builders %d, visitors %d in %d games, first visit round %s | visitors dead within 20 rounds of the first visit %d: %s | all deaths by side:cause %s" % (
            pop, sel, len(rows), nb, vis, sum(1 for r in rows if r["builders"]["visitors"]), q3([r["builders"]["first_visit"] for r in rows]),
            sum(d20.values()), json.dumps(d20, sort_keys=True), json.dumps(dth, sort_keys=True)))
    print("-- by opponent (all versions): visitors, dead within 20 rounds, cause")
    for pop in ("band", "top8"):
        for opp in sorted(set(r["opp"] for r in R if r["pop"] == pop)):
            rows = [r for r in R if r["pop"] == pop and r["opp"] == opp]
            d20 = {}
            for r in rows:
                for k, v in r["builders"]["visit_dead20"].items():
                    d20[k] = d20.get(k, 0) + v
            vis = sum(r["builders"]["visitors"] for r in rows)
            print("   %-5s %-24s games %3d visitors %4d dead<=20 %4d %s | their mines built (all games) %d, spikes %d" % (
                pop, opp[:24], len(rows), vis, sum(d20.values()), json.dumps(d20, sort_keys=True),
                sum(r["emines"] for r in rows), sum(r["espikes_total"] for r in rows)))

    print("\n== T7. spikes of ours that stood beside an enemy line tile (any reason: salvo cover, home_clear, forward)")
    seen = set()
    F = []
    for r in R:
        if r["gid"] in seen:
            continue
        seen.add(r["gid"])
        for f in r["fwd"]:
            F.append((r, f))
    print("spikes %d in %d games (each game once)" % (len(F), len(set(r["gid"] for r, f in F))))
    for lab, sel in (("all", lambda r, f: True), ("d2 of their core", lambda r, f: f["d"] <= 2), ("d3+", lambda r, f: f["d"] >= 3),
                     ("vs top8", lambda r, f: r["pop"] == "top8"), ("vs band only", lambda r, f: r["pop"] == "band")):
        xs = [(r, f) for r, f in F if sel(r, f)]
        dead = [f for r, f in xs if f["died"] is not None]
        print("  %-18s n %3d | removed %3d (life %s; <= 16 rounds %d) | killed >= 1 line tile %3d (tiles killed sum %d) | enemy healed beside it %3d | enemy builder hit it %3d | an enemy spike or turret fired at it %3d" % (
            lab, len(xs), len(dead), q3([f["died"] - f["born"] for f in dead]), sum(1 for f in dead if f["died"] - f["born"] <= 16),
            sum(1 for r, f in xs if f["kills"] >= 1), sum(f["kills"] for r, f in xs), sum(1 for r, f in xs if f["eheals"] >= 1),
            sum(1 for r, f in xs if f["eatk"] >= 1), sum(1 for r, f in xs if f["efire"])))

    for opp in sorted(set(r["opp"] for r, f in F)):
        xs = [(r, f) for r, f in F if r["opp"] == opp]
        dead = [f for r, f in xs if f["died"] is not None]
        print("  %-22s n %3d (tags %s) | nearer our core than theirs %3d | removed %3d (life %s) | tiles killed sum %4d | enemy healed beside it %3d | an enemy spike or turret fired at it %3d" % (
            opp[:22], len(xs), ",".join(sorted(set(r["tag"] for r, f in xs))), sum(1 for r, f in xs if f["do"] < f["d"]), len(dead),
            q3([f["died"] - f["born"] for f in dead]), sum(f["kills"] for r, f in xs), sum(1 for r, f in xs if f["eheals"] >= 1), sum(1 for r, f in xs if f["efire"])))
    fk = {}
    for r, f in F:
        for k, v in f["efire"].items():
            fk[k] = fk.get(k, 0) + 1
    print("  spikes of ours fired at, by the kind that fired (a spike can be counted under several): %s" % json.dumps(fk, sort_keys=True))
    print("\n== T8. what the enemy's builders heal (heal actions by the kind of building on the healed tile; all rounds)")
    for pop in ("band", "top8"):
        for opp in sorted(set(r["opp"] for r in R if r["pop"] == pop)):
            rows = [r for r in R if r["pop"] == pop and r["opp"] == opp]
            h = {}
            for r in rows:
                for k, v in r["eheal"].items():
                    h[k] = h.get(k, 0) + v
            print("   %-5s %-24s games %3d | games with a line heal %3d | %s" % (pop, opp[:24], len(rows), sum(1 for r in rows if r["eheal"].get("line")),
                                                                         json.dumps(h, sort_keys=True)))

    print("\n== T9. the squad form: 20 rounds after our first departure (arr), games with no FIRE")
    for pop, sel, rows in pops():
        for won in (False, True):
            rs = [r for r in rows if r["won"] == won and r["fire"] is None and "arr" in r["samples"]]
            if not rs:
                continue
            ss = [r["samples"]["arr"] for r in rs]
            ex = [s for s in ss if s["conn"] >= 1 and s.get("exp", 0) >= 1]
            print("%s/%s %s departed, never fired: n %3d (of %d with a departure) | their conn>=1 %d | exposed cut tile %d | walk from our nearest builder (safe) %s | best cut %s of %s | our Ti %s, spike cost [model] %s, affordable %d | our stock %s" % (
                pop, sel, "won " if won else "lost", len(rs), sum(1 for r in rows if r["won"] == won and r["go"] is not None),
                sum(1 for s in ss if s["conn"] >= 1), len(ex), q3([s["near_exp"]["db"] for s in ex]),
                med([s["best_exp"]["cut"] for s in ex]), med([s["conn"] for s in ex]), q3([s["ti"] for s in ss]),
                q3([s["spike_cost"] for s in ss]), sum(1 for s in ss if s["ti"] >= s["spike_cost"]), q3([s["stock"] for s in ss])))

    print("\n== T11. lost games by opponent: how they ended, and where the triggers leave them")
    for pop in ("band", "top8"):
        for opp in sorted(set(r["opp"] for r in R if r["pop"] == pop)):
            ls = [r for r in R if r["pop"] == pop and r["opp"] == opp and not r["won"]]
            if not ls:
                continue
            wc = {}
            for r in ls:
                wc[r["wc"]] = wc.get(r["wc"], 0) + 1
            pre = [r for r in ls if trig(r, "D12PRE")]
            print("   %-5s %-22s lost %3d: %s; rounds %s | no TOUCH %3d | TOUCH, never dry %3d | dry but not D12PRE %3d | D12PRE %3d (ended by core kill %d, rounds %s, d12 %s)" % (
                pop, opp[:22], len(ls), json.dumps(wc, sort_keys=True), q3([r["rounds"] for r in ls]),
                sum(1 for r in ls if r["t0"] is None), sum(1 for r in ls if r["t0"] is not None and r["dry"] is None),
                sum(1 for r in ls if r["dry"] is not None and not trig(r, "D12PRE")), len(pre),
                sum(1 for r in pre if r["wc"] == "core_destroyed"), q3([r["rounds"] for r in pre]), q3([r["d12"] for r in pre])))
    print("\n== T10. maps (each game once): games, TOUCH, DRY, DRY lost")
    seen = set()
    M = {}
    for r in R:
        if r["gid"] in seen:
            continue
        seen.add(r["gid"])
        m = M.setdefault(r["map"], [0, 0, 0, 0])
        m[0] += 1
        m[1] += trig(r, "TOUCH")
        m[2] += trig(r, "DRY")
        m[3] += trig(r, "DRY") and not r["won"]
    for k in sorted(M):
        print("   %-9s %s" % (k, M[k]))
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
