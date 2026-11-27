"""Tables of items 3, 4, 5 from cf28.json (counts and facts only, no verdict): scene classes, fidelity, hit/indistinct/miss branches, the unmeasurable share, cost
per raid, harm cells. Writes cfsum28.md (and cf28_scenes.md: one row per game and part).
  python3 -I experiments/2026-11-27-arg12-material/cfsum28.py > experiments/2026-11-27-arg12-material/cfsum28_log.txt"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402

TEN, PINNED, OTHERS = L.common.TEN, L.common.PINNED, L.common.OTHERS


def groups():
    return [("pinned five", PINNED), ("other five", OTHERS), ("all ten", TEN)] + [(t, (t,)) for t in TEN]


def classify(x):
    sc = x["scene"]
    fo = x["fid"]
    f1, f2 = fo["f1"]["ok"], fo["f2_ok"]
    f2_noex = fo["f2_ok_without_14_2"]
    if not (f1 and f2):
        cl = "out"
    else:
        m = sc["miss"]
        if sc["i"] and sc["ii"]:
            cl = "hit"
        elif sc["i"]:
            cl = "indistinct_cf"        # killed by t, but the counterfactual also lost / lacks it
        elif "x4" in m:
            cl = "indistinct_x4"
        elif "x6" in m:
            cl = "indistinct_x6"
        elif "unexplained" in m:
            cl = "miss_unexplained"
        elif any(k in m for k in ("x1", "x2", "x3", "x5")):
            cl = "miss_explained"
        else:
            cl = "miss_unexplained"
    return cl, f1, f2, f2_noex


def main():
    res = json.load(open(os.path.join(HERE, "cf28.json")))
    md = []
    out_scenes = []
    cl_all = {}
    for part in ("C1", "C2"):
        rows = []
        pr = [x for x in res if x["part"] == part]
        md.append("\n### %s: scenes (first spike of the part per game, react arm vs the part off)\n" % part)
        for lab, teams in groups():
            sel = [x for x in pr if x["team"] in teams]
            pair = [x for x in sel if x.get("react_from") is not None]
            sc = [x for x in pair if x.get("scene")]
            c = collections.Counter()
            f1n = f2n = f2x = 0
            for x in sc:
                cl, f1, f2, f2e = classify(x)
                c[cl] += 1
                f1n += f1; f2n += f2; f2x += f2e
                cl_all[(part, x["gid"])] = cl
            exu = sum(x["fid"]["n_exempt_unit"] for x in sc)
            ex = sum(x["fid"]["n_exempt"] for x in sc)
            tot = len(sc)
            non_ore = len([x for x in sel if x["map"] != "oresund"])
            rows.append((lab, len(sel), non_ore, len(pair), tot, f1n, f2n, f2x, c["out"], c["hit"], c["indistinct_cf"], c["indistinct_x4"], c["indistinct_x6"], c["miss_explained"], c["miss_unexplained"], ex, exu))
        md.append(L.table(("group", "games", "non-oresund", "games where the part-off run leaves the server game (pair exists)", "scenes", "F1 ok", "F2 ok (14.2 exempt)", "F2 ok (without 14.2)", "fidelity out", "hit", "indistinct (cf also lost it)", "indistinct x4", "indistinct x6", "miss explained", "miss unexplained", "F2 12.3-exempt lines", "F2 14.2-exempt lines"), rows))
        # pooled unmeasurable share
        sc = [x for x in pr if x.get("scene")]
        n = len(sc)
        out = sum(1 for x in sc if classify(x)[0] == "out")
        out_noex = sum(1 for x in sc if not (x["fid"]["f1"]["ok"] and x["fid"]["f2_ok_without_14_2"]))
        md.append("\n%s pooled over the ten opponents: scenes %d, fidelity out %d (share %s; the 1/3 line is %.1f), without the 14.2 exemption %d (share %s)\n" % (
            part, n, out, "%.3f" % (out / float(n)) if n else "-", n / 3.0, out_noex, "%.3f" % (out_noex / float(n)) if n else "-"))
        # miss branches
        br = collections.Counter()
        for x in sc:
            for k, v in x["scene"]["miss"].items():
                br[k] += 1
        md.append("miss branch labels over all scenes (multi-label; not only countable ones): %s\n" % dict(br))
        # list of scenes
        for x in sorted(sc, key=lambda x: (x["team"], x["map"])):
            s = x["scene"]
            out_scenes.append((part, x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], x["react_from"], x["r_part"], "r%s %s" % (s["b"], s["t"]), s.get("kind"), len(s["K"]), len(s["killed_by_t"]), s["i"], s["ii"], dict(s["miss"]) if s["miss"] else "-",
                              x["fid"]["f1"]["first_divergence"], x["fid"]["f1"]["ok"], x["fid"]["f2_ok"], x["fid"]["n_counted"], x["fid"]["n_exempt"], x["fid"]["n_exempt_unit"], classify(x)[0]))
    # cost
    md.append("\n## Item 4: cost per raid (b <= 150), counted hits = first scene a hit that passes F1 and F2\n")
    for part in ("C1", "C2"):
        for which in ("counted hits", "all raids with a spike <= r150"):
            rows = []
            for lab, teams in groups()[:3]:
                sel = [x for x in res if x["part"] == part and x["team"] in teams and x.get("cost")]
                if which == "counted hits":
                    sel = [x for x in sel if cl_all.get((part, x["gid"])) == "hit"]
                n = len(sel)
                if not n:
                    rows.append((lab, 0) + ("-",) * 15)
                    continue
                g = lambda k: [x["cost"][k] for x in sel]
                sp = sum(g("spike_cost")); sc_ = sum(g("scale_term")); dl = sum(g("delay"))
                rows.append((lab, n, sum(x["cost"]["n_spikes_150"] for x in sel), L.med(g("gain")), L.med(g("spike_cost")), L.med(g("scale_term")), L.med(g("delay")), L.med(g("delay_any")), L.med(g("delay_occ")), L.med(g("spent")),
                             sum(g("cost_miss")), sum(g("cost_miss_cap")), sum(g("cost_miss_any")), sum(g("cost_miss_occ")), sum(g("cost_miss_no_delay")),
                             "%.3f" % (sc_ / (sp + sc_ + 2.5 * dl)) if (sp + sc_ + 2.5 * dl) else "-", "%.3f" % (sc_ / (sp + sc_)) if (sp + sc_) else "-"))
            md.append("\n%s, %s (gain = killed K buildings + 2.5 x interrupted rounds; spent = spike DL cost + scale term while the spike lives + 2.5 x delay; delay readings: lit = first arm give of the ore at a round >= a (none: r_close + 1); any = 0 when the arm gave the ore at or before a; occ = k-th give of the ore matched):\n" % (part, which))
            md.append(L.table(("group", "raids", "spikes", "gain median", "spike cost median", "scale term median", "delay median (lit)", "delay median (any)", "delay median (occ)", "spent median (lit)", "cost miss (lit)", "cost miss (lit, capped at r_close+1)", "cost miss (any)", "cost miss (occ)", "cost miss (no delay)", "scale-term share of spent (with delay lit)", "scale-term share (spike + scale only)"), rows))
    # per-raid rows
    rr = []
    for x in sorted(res, key=lambda x: (x["part"], x["team"], x["map"])):
        c = x.get("cost")
        if c:
            rr.append((x["part"], x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], cl_all.get((x["part"], x["gid"]), "-"), c["n_spikes_150"], c["gain_bld"], c["cut_rounds"], c["gain"], c["spike_cost"], c["spike_cost_model"], c["scale_term"],
                       c["delay"], c["delay_cap"], c["delay_any"], c["delay_occ"], c["spent"], c["spent_no_delay"], "/".join(str(k) for k in c["kinds"])))
    # kind gains (12.9)
    md.append("\n## 12.9: gain per spike by `kind=cut|ring` (C1 spikes <= r150; gain of a spike = killed K value + 2.5 x the interrupted rounds first attributed to it)\n")
    rows = []
    for which in ("all raids", "counted hits"):
        agg = collections.defaultdict(list)
        for x in res:
            if x["part"] != "C1" or not x.get("cost"):
                continue
            if which == "counted hits" and cl_all.get(("C1", x["gid"])) != "hit":
                continue
            for k, sp in zip(x["cost"]["kinds"], x["cost"]["spikes"]):
                agg[k].append(sp["gain_bld"] + 2.5 * sp["cut_rounds"])
        for k, v in sorted(agg.items()):
            rows.append((which, k, len(v), "%.1f" % (sum(v) / float(len(v))), L.med(v)))
    md.append(L.table(("set", "kind", "spikes", "mean gain per spike", "median"), rows))
    # harm
    md.append("\n## Item 5: harm cell (arm r150 connected Ti of ours < part-off; mechanism filters)\n")
    for part in ("C1", "C2"):
        rows = []
        for lab, teams in groups()[:3]:
            sel = [x for x in res if x["part"] == part and x["team"] in teams and x.get("harm")]
            hits = len([x for x in sel if cl_all.get((part, x["gid"])) == "hit"])
            less = [x for x in sel if x["harm"]["less"]]
            hm = [x for x in sel if x["harm"]["harm"]]
            if part == "C1":
                f = [x for x in less if x["harm"]["filter"]]
                rows.append((lab, len(sel), hits, len(less), len(f), len(hm), sum(1 for x in less if x["harm"]["n1_ore_lost"]), sum(1 for x in less if x["harm"]["n2_turns"])))
            else:
                f = [x for x in less if x["harm"]["first_div_is_pass"]]
                rows.append((lab, len(sel), hits, len(less), len(f), len(hm), sum(1 for x in less if x["harm"]["deaths_arm"] == x["harm"]["deaths_cf"]), "-"))
        if part == "C1":
            md.append("\nC1: (a) less = arm r150 connected Ti < raid-off; filter = (n1) an ore the raider got in the part-off run is a connected Ti harvester there and not in the arm, or (n2) the raider spent a turn on ld/hold/defend in [r_name, 150] in the part-off run (`pkg3 turn`)\n")
            md.append(L.table(("group", "games with a pair", "counted-hit games", "less (a)", "less and a filter", "harm cells", "less and (n1)", "less and (n2)"), rows))
        else:
            md.append("\nC2: less = arm r150 connected Ti < part-off; first divergence = the first C2 placement (r_part in {r_pass, r_pass - 1}); builder deaths equal in [r_part, r150]\n")
            md.append(L.table(("group", "games with a pair", "counted-hit games", "less", "less and first divergence is the placement", "harm cells", "less and equal deaths", "-"), rows))
    open(os.path.join(HERE, "cfsum28.md"), "w").write("\n".join(md))
    sm = [L.table(("part", "opponent", "map", "game", "from", "r_part", "scene", "kind", "K", "killed by t", "i", "ii", "miss", "F1 first div", "F1", "F2", "F2 counted", "12.3 exempt", "14.2 exempt", "class"), out_scenes)]
    sm.append("\n\nper-raid cost rows\n\n" + L.table(("part", "opponent", "map", "game", "class", "spikes<=150", "gain_bld", "cut rounds", "gain", "spike cost (DL)", "spike (model)", "scale term", "delay lit", "delay lit capped", "delay any", "delay occ", "spent lit", "spent no delay", "kinds"), rr))
    hr = []
    for x in sorted(res, key=lambda x: (x["part"], x["team"], x["map"])):
        h = x.get("harm")
        if not h:
            continue
        if x["part"] == "C1":
            hr.append((x["part"], x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], x["react_from"], x["r_part"], h["r"], h["arm_ti"], h["cf_ti"], h["less"], h["name_round"], h["n"], len(h["n1_ore_lost"]), h["n2_turns"], h["harm"]))
        else:
            hr.append((x["part"], x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], x["react_from"], x["r_part"], h["r"], h["arm_ti"], h["cf_ti"], h["less"], h["first_pass_round"], h["first_div_is_pass"], "%s/%s" % (h["deaths_arm"], h["deaths_cf"]), "-", h["harm"]))
    sm.append("\n\nper-game harm cells (C1: name round, raider n, n1 ores lost, n2 turns; C2: first pass round, first divergence is the placement, builder deaths arm/cf)\n\n" + L.table(("part", "opponent", "map", "game", "from", "r_part", "r", "arm Ti", "cf Ti", "less", "name / first pass r", "n / div is pass", "n1 / deaths a/c", "n2", "harm"), hr))
    open(os.path.join(HERE, "cf28_scenes.md"), "w").write("\n".join(sm))
    print("\n".join(md))


if __name__ == "__main__":
    main()
