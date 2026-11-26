#!/usr/bin/env python3
"""arg11 count tables from rows.jsonl.gz (spike_count.py). Counts only, no verdict.
Sides: U = our side vs a top-10 team (group a), U20 = U with our version >= 20, W = our side in the two pinned windows
(v20 holdn + v26), T = both sides of top-10 vs top-10 (group b), O = the top-10 side in group a (defending against us).
Usage: python3 -I experiments/2026-11-26-arg11-count/tables.py > tables.md"""
import gzip
import json
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = 150


def q(v, ps=(0.25, 0.5, 0.75)):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "-"
    return "/".join(str(v[min(len(v) - 1, int(p * len(v)))]) for p in ps)


def pct(a, b):
    return "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "%d/0" % a


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def load():
    rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt")]
    sets = defaultdict(list)
    for r in rows:
        if r["group"] == "a" and r["is_us"]:
            sets["U"].append(r)
            if (r["version"] or 0) >= 20:
                sets["U20"].append(r)
        if r["group"] == "a" and not r["is_us"]:
            sets["O"].append(r)
        if r["group"] == "b":
            sets["T"].append(r)
        if r["window"] and r["is_us"]:
            sets["W"].append(r)
            sets["W_" + r["window"]].append(r)
    return sets


def alive_at(h, r):
    return h["born"] <= r and (h["died"] is None or h["died"] > r)


def reached(row, r):
    return row["rounds"] > r


def main():
    S = load()
    names = ("U", "U20", "W", "W_v20holdn", "W_v26", "T", "O")
    print("# arg11 count tables (rows.jsonl.gz; window r0-300, column r150 = state after round 150)\n")
    print("sides:", {k: len(S[k]) for k in names})
    # ------------------------------------------------------------ 1. side level
    print("\n## 1. side level (sides that reached r150)\n")
    print("| set | sides | harv born <=150 | spike-killed harv <=150 | sides with >=1 | belts spike-killed <=150 | cut (live line) <=150 | spike-killed harv <=300 |")
    print("|---|---|---|---|---|---|---|---|")
    for k in names:
        ss = [r for r in S[k] if reached(r, R1)]
        if not ss:
            continue
        hb = [sum(1 for h in r["harv"] if h["born"] <= R1) for r in ss]
        hk = [sum(1 for h in r["harv"] if h["cause"] == "spike" and h["died"] <= R1) for r in ss]
        hk3 = [sum(1 for h in r["harv"] if h["cause"] == "spike") for r in ss]
        bk = [sum(1 for b in r["belts"] if b["died"] <= R1) for r in ss]
        bc = [sum(1 for b in r["belts"] if b["died"] <= R1 and b["live"]) for r in ss]
        print("| %s | %d | %.2f | %.2f | %s | %.2f | %.2f | %.2f |" % (k, len(ss), mean(hb), mean(hk), pct(sum(1 for x in hk if x), len(ss)),
                                                                 mean(bk), mean(bc), mean(hk3)))
    # ------------------------------------------------------------ 2. exposure and survival
    print("\n## 2. harvesters born <= r150: an enemy spike at Chebyshev 1 during the harvester's life (to r300), and what followed\n")
    print("| set | harv | with adj spike | of those killed by spike | adj spike stood before the harvester | adj spike on a tile free at the harvester's birth | kill delay q1/med/q3 | heal>0 | heals per exposed | spike died before H | builder attacks on spike>0 | turret shots on spike>0 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in names:
        hs = [h for r in S[k] for h in r["harv"] if h["born"] <= R1]
        ex = [h for h in hs if h.get("first_adj")]
        kd = [h for h in ex if h["cause"] == "spike"]
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %.2f | %s | %s | %s |" % (
            k, len(hs), pct(len(ex), len(hs)), pct(len(kd), len(ex)),
            pct(sum(1 for h in ex if h["first_adj"]["pre_existing"]), len(ex)),
            pct(sum(1 for h in ex if h["first_adj"]["tile_free_at_birth"]), len(ex)),
            q([h.get("kill_delay") for h in kd]),
            pct(sum(1 for h in ex if h["resp"]["heals"] > 0), len(ex)), mean(h["resp"]["heals"] for h in ex),
            pct(sum(1 for h in ex if h["resp"]["spike_died_before_h"]), len(ex)),
            pct(sum(1 for h in ex if h["resp"]["attacks_on_spike"] > 0), len(ex)),
            pct(sum(1 for h in ex if h["resp"]["shots_on_spike"] > 0), len(ex))))
    print("\nexposed and survived to r300 or the game end (not killed by spike), by first response seen:")
    for k in ("U", "T"):
        ex = [h for r in S[k] for h in r["harv"] if h["born"] <= R1 and h.get("first_adj")]
        sv = [h for h in ex if h["cause"] != "spike"]
        c = Counter()
        for h in sv:
            rs = h["resp"]
            tag = ("spike_died" if rs["spike_died_before_h"] else "") + ("+heal" if rs["heals"] else "") + \
                  ("+selfrem" if h["cause"] == "self_removed" else "") + ("+other_death:%s" % h["cause"] if h["cause"] not in (None, "self_removed") else "")
            c[tag or "outlived_window"] += 1
        print("- %s: survived %d of %d exposed: %s" % (k, len(sv), len(ex), dict(c.most_common())))
        c2 = Counter(h["resp"]["spike_cause"] for h in ex if h["resp"]["spike_died_before_h"])
        print("  spike death cause when the spike died first: %s" % dict(c2))
    # ------------------------------------------------------------ 3. ring at birth
    print("\n## 3. free ring tiles (spike-able, R-SPK-02 block excluded, ore counted) at the harvester's birth, by Chebyshev distance to its own core\n")
    print("| set | band | harv | free0 q1/med/q3 | free0 = 0 | mean free0 | own barriers in ring at birth+10 (mean) | exposed | killed by spike |")
    print("|---|---|---|---|---|---|---|---|---|")
    bands = ((0, 3), (4, 6), (7, 10), (11, 99))
    for k in ("U", "U20", "T", "O"):
        hs = [h for r in S[k] for h in r["harv"] if h["born"] <= R1]
        for lo, hi in bands:
            b = [h for h in hs if h["core_d"] is not None and lo <= h["core_d"] <= hi]
            if not b:
                continue
            print("| %s | %d-%d | %d | %s | %s | %.2f | %.2f | %s | %s |" % (
                k, lo, hi, len(b), q([h["free0"] for h in b]), pct(sum(1 for h in b if h["free0"] == 0), len(b)),
                mean(h["free0"] for h in b), mean(h["own_barrier10"] for h in b),
                pct(sum(1 for h in b if h.get("first_adj")), len(b)), pct(sum(1 for h in b if h["cause"] == "spike"), len(b))))
    # ------------------------------------------------------------ 4. killer spikes (ours as defender)
    print("\n## 4. enemy spikes that killed our harvester or our belt (U, spike born <= r300)\n")
    for k in ("U", "U20", "W", "T"):
        ks = [x for r in S[k] for x in r["killers"]]
        kh = [x for x in ks if x["n_harv"]]
        kc = [x for x in ks if x["n_cut"]]
        print("### %s: killer spikes %d (killed a harvester %d, cut a live line %d, both %d)\n" % (
            k, len(ks), len(kh), len(kc), sum(1 for x in ks if x["n_harv"] and x["n_cut"])))
        wb = [x for x in ks if x["builder"] is not None]
        print("- builder found by the build event: %s" % pct(len(wb), len(ks)))
        print("- spike tile Chebyshev to our core q1/med/q3: all %s, harvester killers %s, cut killers %s" % (
            q([x["core_d"] for x in ks]), q([x["core_d"] for x in kh]), q([x["core_d"] for x in kc])))
        print("- killed harvester Chebyshev to our core q1/med/q3: %s; within 6: %s" % (
            q([x["harv_core_d"] for x in kh]), pct(sum(1 for x in kh if x["harv_core_d"] <= 6), len(kh))))
        print("- harvester age at the spike's birth q1/med/q3: %s" % q([x["harv_age"] for x in kh]))
        print("- spike tile free at the killed harvester's birth (a ring then would have covered it): %s" % pct(
            sum(1 for x in kh if x["tile_free_at_harv_birth"]), len(kh)))
        print("- free ring tiles of the killed harvester the round before the spike q1/med/q3: %s; =1 (only the spike's tile): %s" % (
            q([x["harv_ring_free_before"] for x in kh]), pct(sum(1 for x in kh if x["harv_ring_free_before"] == 1), len(kh))))
        print("- our barriers in that ring the round before: >0 %s" % pct(sum(1 for x in kh if x["own_barrier_ring_before"]), len(kh)))
        print("- our barrier beside the spike tile: %s" % pct(sum(1 for x in ks if x["own_barrier_beside"]), len(ks)))
        print("- spike tile empty all 10 rounds before: %s" % pct(sum(1 for x in ks if x["tile_empty_rounds"] == 10), len(ks)))
        fs = [x for x in wb if x.get("first_seen") is not None]
        print("- placing builder ever in our vision before placing: %s; lead (b - first seen) q1/med/q3: %s; lead >= 7: %s" % (
            pct(len(fs), len(wb)), q([x["lead"] for x in fs]), pct(sum(1 for x in fs if x["lead"] >= 7), len(wb))))
        print("- at first sight: Chebyshev to our core q1/med/q3 %s, to the spike tile %s" % (
            q([x.get("fs_core_d") for x in fs]), q([x.get("fs_tile_d") for x in fs])))
        print("- rounds in our vision in [b-30, b] q1/med/q3: %s" % q([x.get("vis30") for x in wb]))
        print("- builder stand Chebyshev to our core q1/med/q3: %s" % q([x.get("bstand_core_d") for x in wb]))
        print("- on an existing gunner line (first seen..b) >0: %s, sentinel line >0: %s, beside our spike >0: %s" % (
            pct(sum(1 for x in wb if x.get("on_gun")), len(wb)), pct(sum(1 for x in wb if x.get("on_sen")), len(wb)),
            pct(sum(1 for x in wb if x.get("beside_spike")), len(wb))))
        print("- on a gunner line >= 6 rounds: %s; sentinel line >= 3 rounds: %s" % (
            pct(sum(1 for x in wb if (x.get("on_gun") or 0) >= 6), len(wb)), pct(sum(1 for x in wb if (x.get("on_sen") or 0) >= 3), len(wb))))
        print("- dwell within Chebyshev 2 of the spike tile ending at b, q1/med/q3: %s; >= 7: %s" % (
            q([x.get("dwell2") for x in wb]), pct(sum(1 for x in wb if (x.get("dwell2") or 0) >= 7), len(wb))))
        print("- our nearest builder, Manhattan to a build stand of the spike tile, at first sight q1/med/q3 %s, at b-10 %s; <= lead at first sight: %s" % (
            q([x.get("own_bot_md_fs") for x in fs]), q([x.get("own_bot_md_b10") for x in wb]),
            pct(sum(1 for x in fs if x.get("own_bot_md_fs") is not None and x["own_bot_md_fs"] <= x["lead"]), len(fs))))
        print("- our ammo at b >= 24 (six gunner shots): %s; >= 30 (three sentinel shots): %s; Ti at b q1/med/q3 %s\n" % (
            pct(sum(1 for x in ks if x["S_ammo"] >= 24), len(ks)), pct(sum(1 for x in ks if x["S_ammo"] >= 30), len(ks)),
            q([x["S_ti"] for x in ks])))
        if k == "U":
            byo = defaultdict(list)
            for r in S[k]:
                for x in r["killers"]:
                    byo[r["opp_name"]].append(x)
            print("by opponent (killer spikes, dwell2 med, lead med, on gun>0):")
            for o, v in sorted(byo.items(), key=lambda kv: -len(kv[1])):
                vv = [x for x in v if x["builder"] is not None]
                print("- %s: %d, dwell2 %s, lead %s, gun>0 %s" % (o, len(v), q([x.get("dwell2") for x in vv]),
                                                                q([x.get("lead") for x in vv]), pct(sum(1 for x in vv if x.get("on_gun")), len(vv))))
            print()
    # ------------------------------------------------------------ 5. part c
    print("\n## 5. tiles of harvesters killed by spikes (died <= r300)\n")
    print("| set | killed | Ti ore | killing spikes gone (none at Cheb 1) in window | rounds to gone q1/med/q3 | rebuilt by us on the tile | enemy building on the tile later | our builder beside the empty tile after gone | rounds gone->beside q1/med/q3 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in ("U", "U20", "W", "T"):
        hs = [h for r in S[k] for h in r["harv"] if h["cause"] == "spike"]
        a = [h["after"] for h in hs]
        gone = [(h, x) for h, x in zip(hs, a) if x["spike_gone"] is not None]
        bes = [(h, x) for h, x in gone if x["builder_beside_after_gone"] is not None]
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
            k, len(hs), pct(sum(1 for h in hs if h["ti"]), len(hs)), pct(len(gone), len(hs)),
            q([x["spike_gone"] - h["died"] for h, x in gone]), pct(sum(1 for x in a if x["rebuild"] is not None), len(hs)),
            pct(sum(1 for x in a if x["enemy_bld"] is not None), len(hs)), pct(len(bes), len(hs)),
            q([x["builder_beside_after_gone"] - x["spike_gone"] for h, x in bes])))
    # ------------------------------------------------------------ 6. side pattern
    print("\n## 6. what stands near the harvesters (Chebyshev 2 of a harvester alive at r150), per side that reached r150\n")
    print("| set | sides | harv alive | barrier | mine | spike | gunner | sentinel | all barriers | all mines | all spikes | self-removed harv with adj enemy spike (r300) | without |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in names:
        ss = [r for r in S[k] if "r150" in r["summary"]]
        if not ss:
            continue
        sm = [r["summary"] for r in ss]
        print("| %s | %d | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f |" % (
            k, len(ss), mean(s["r150"]["harv_alive"] for s in sm),
            *[mean(s["r150"]["near2"][x] for s in sm) for x in ("barrier", "mine", "spike", "gunner", "sentinel")],
            *[mean(s["r150"]["all"][x] for s in sm) for x in ("barrier", "mine", "spike")],
            mean(s["selfrem_adj_spike"] for s in sm), mean(s["selfrem_no_spike"] for s in sm)))
    byt = defaultdict(list)
    for r in S["T"] + S["O"]:
        if "r150" in r["summary"]:
            byt[r["opp_name"] if r["group"] == "a" else "?"].append(r)
    # per top team (as defender) in group b and O
    tm = defaultdict(list)
    for r in S["T"] + S["O"]:
        if "r150" in r["summary"]:
            tm[r["team_id"][:8]].append(r)
    print("\nper top team as defender (T and O together; team id prefix), near-harvester barriers / mines / spikes at r150, and harvester spike exposure / kill:")
    for t, v in sorted(tm.items(), key=lambda kv: -len(kv[1])):
        hs = [h for r in v for h in r["harv"] if h["born"] <= R1]
        ex = [h for h in hs if h.get("first_adj")]
        print("- %s (%d sides): barrier %.2f, mine %.2f, spike %.2f; exposed %s, killed given exposed %s" % (
            t, len(v), mean(r["summary"]["r150"]["near2"]["barrier"] for r in v), mean(r["summary"]["r150"]["near2"]["mine"] for r in v),
            mean(r["summary"]["r150"]["near2"]["spike"] for r in v), pct(len(ex), len(hs)), pct(sum(1 for h in ex if h["cause"] == "spike"), len(ex))))
    # ------------------------------------------------------------ 7. firing frequency per game
    print("\n## 7. firing frequency per game (our side, sides that reached r150; per game = per our side)\n")
    for k in ("U", "U20", "W"):
        ss = [r for r in S[k] if reached(r, R1)]
        n = len(ss)
        f_ring = [sum(1 for h in r["harv"] if h["born"] <= R1 and h["core_d"] is not None and h["core_d"] <= 6 and h["free0"] > 0) for r in ss]
        f_ring_all = [sum(1 for h in r["harv"] if h["born"] <= R1 and h["free0"] > 0) for r in ss]
        bar6 = [sum(h["free0"] for h in r["harv"] if h["born"] <= R1 and h["core_d"] is not None and h["core_d"] <= 6) for r in ss]
        barall = [sum(h["free0"] for h in r["harv"] if h["born"] <= R1) for r in ss]
        cov = []
        for r in ss:
            for h in r["harv"]:
                if h["cause"] == "spike" and h["died"] <= R1:
                    cov.append(h)
        c_birth = sum(1 for h in cov if h.get("first_adj") and h["first_adj"]["tile_free_at_birth"])
        c_birth6 = sum(1 for h in cov if h.get("first_adj") and h["first_adj"]["tile_free_at_birth"] and h["core_d"] <= 6)
        hunt = [sum(1 for x in r["killers"] if x["born"] <= R1 and x["builder"] is not None and (x.get("dwell2") or 0) >= 7) for r in ss]
        hunt_g = [sum(1 for x in r["killers"] if x["born"] <= R1 and (x.get("on_gun") or 0) >= 6) for r in ss]
        reb = [sum(1 for h in r["harv"] if h["cause"] == "spike" and h["died"] <= R1 and h["after"]["spike_gone"] is not None
                   and h["after"]["spike_gone"] <= R1 and h["after"]["rebuild"] is None) for r in ss]
        reb_b = [sum(1 for h in r["harv"] if h["cause"] == "spike" and h["died"] <= R1 and h["after"]["builder_beside_after_gone"] is not None
                     and h["after"]["builder_beside_after_gone"] <= R1 and h["after"]["rebuild"] is None) for r in ss]
        print("### %s (%d games)\n" % (k, n))
        print("- ring at birth (harvester born <= r150, core Chebyshev <= 6, free ring tiles > 0): per game mean %.2f, games with >= 1: %s; barriers needed per game mean %.2f (any distance: %.2f harvesters, %.2f barriers)" % (
            mean(f_ring), pct(sum(1 for x in f_ring if x), n), mean(bar6), mean(f_ring_all), mean(barall)))
        print("- spike-killed harvesters (<= r150) whose first adjacent spike stood on a tile free at the harvester's birth: %s (core <= 6: %d)" % (pct(c_birth, len(cov)), c_birth6))
        print("- killer spikes (born <= r150) whose builder dwelt >= 7 rounds within Chebyshev 2 before placing: per game %.2f, games >= 1: %s" % (mean(hunt), pct(sum(1 for x in hunt if x), n)))
        print("- killer spikes (born <= r150) whose builder stood >= 6 rounds on an existing gunner line: per game %.2f, games >= 1: %s" % (mean(hunt_g), pct(sum(1 for x in hunt_g if x), n)))
        print("- killed harvester tiles (<= r150) with the killing spikes gone by r150 and not rebuilt: per game %.2f (games >= 1: %s); of those with our builder beside by r150: %.2f (games >= 1: %s)\n" % (
            mean(reb), pct(sum(1 for x in reb if x), n), mean(reb_b), pct(sum(1 for x in reb_b if x), n)))


if __name__ == "__main__":
    main()
