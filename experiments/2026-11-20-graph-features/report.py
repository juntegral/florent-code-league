"""Aggregate per_game/*.json into report.json and report.txt (questions a-d of README in report.md).

Usage: python3 -I experiments/2026-11-20-graph-features/report.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from graphval import DISSECT  # noqa: E402

H = 200          # early-warning horizon = the SPIKE_STRANGLE tag horizon (tools/replay/losstag.py RULES early_round)
EVENTS = ["top3_spike", "any_cut_spike", "half_cut_weight_spike", "ring_spike", "cut_turret", "conn_drop2",
          "share_below_0.4", "spike_touch", "spike_cheb2", "spike_cheb4", "spike_any"]
NUMERIC = ["spike_kill1", "spike_kill3"]

out_lines = []


def P(*a):
    s = " ".join(str(x) for x in a)
    out_lines.append(s)
    print(s)


def quart(xs):
    xs = sorted(xs)
    if not xs:
        return None
    n = len(xs)

    def q(p):
        k = (n - 1) * p
        lo = int(k)
        hi = min(lo + 1, n - 1)
        return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 1)
    return {"n": n, "min": xs[0], "q1": q(0.25), "median": q(0.5), "q3": q(0.75), "max": xs[-1]}


def bins(xs):
    b = {"<0 (after)": 0, "0": 0, "1-9": 0, "10-19": 0, "20-49": 0, "50-99": 0, ">=100": 0}
    for x in xs:
        if x < 0:
            b["<0 (after)"] += 1
        elif x == 0:
            b["0"] += 1
        elif x < 10:
            b["1-9"] += 1
        elif x < 20:
            b["10-19"] += 1
        elif x < 50:
            b["20-49"] += 1
        elif x < 100:
            b["50-99"] += 1
        else:
            b[">=100"] += 1
    return b


def ev_round(pg, e):
    if e in NUMERIC:
        return pg["numeric"][e]
    f = pg["firsts"].get(e)
    return f["round"] if f else None


def diss_of(g):
    d = DISSECT.get(g["match_id"][:8])
    if d is None or g["result"] != "loss":
        return None
    if g["map"] not in d[2]:
        return None
    return {"team": d[0], "definition": d[1], "round": d[2][g["map"]]}


def main():
    games = json.load(open(os.path.join(HERE, "games.json")))
    pgs = {}
    for g in games["games"]:
        p = os.path.join(HERE, "per_game", g["key"] + ".json")
        if os.path.isfile(p):
            pgs[g["key"]] = json.load(open(p))
    G = [g for g in games["games"] if g["key"] in pgs]
    rep = {"rule": games["rule"], "n_selected": {"loss": games["n_loss"], "win": games["n_win"]},
           "n_computed": {"loss": sum(g["result"] == "loss" for g in G), "win": sum(g["result"] == "win" for g in G)}}
    P("selected", rep["n_selected"], "computed", rep["n_computed"])

    # sanity: recomputed losstag rounds equal the stored SPIKE_STRANGLE trigger round
    mism = []
    for g in G:
        if g["ss_round"] is not None:
            rc = dict((t, r) for t, r in pgs[g["key"]]["numeric"]["tags_recomputed"])
            if rc.get("SPIKE_STRANGLE") != g["ss_round"]:
                mism.append(g["key"])
    rep["ss_round_mismatch"] = mism
    P("SPIKE_STRANGLE trigger round recomputed == stored:", len(mism) == 0, "mismatches", len(mism))

    SS = [g for g in G if g["ss_round"] is not None]
    NSS = [g for g in G if g["result"] == "loss" and g["ss_round"] is None]
    W = [g for g in G if g["result"] == "win"]
    P("SS losses", len(SS), "other losses", len(NSS), "wins", len(W))

    # ---------------- (a) leads
    P("\n(a) lead = reference round - event round (positive: the event came first)")
    rep["a"] = {}
    for e in EVENTS + NUMERIC:
        rr = [(g, ev_round(pgs[g["key"]], e)) for g in SS]
        hit = [(g, r) for g, r in rr if r is not None]
        lead_tag = [g["ss_round"] - r for g, r in hit]
        dd = [(g, r, diss_of(g)) for g, r in hit]
        lead_diss = [d["round"] - r for g, r, d in dd if d and d["round"] is not None]
        nd = sum(1 for g in SS if diss_of(g) and diss_of(g)["round"] is not None)
        a = {"happens": len(hit), "of": len(SS), "by_r200": sum(1 for _, r in hit if r <= H),
             "before_tag": sum(1 for x in lead_tag if x > 0),
             "lead_tag": quart(lead_tag), "lead_tag_bins": bins(lead_tag),
             "diss_games": nd, "diss_happens": len(lead_diss),
             "lead_diss": quart(lead_diss), "lead_diss_bins": bins(lead_diss)}
        rep["a"][e] = a
        P("%-22s happens %3d/%d  <=r200 %3d  before tag %3d  lead_tag %s" % (
            e, a["happens"], a["of"], a["by_r200"], a["before_tag"], json.dumps(a["lead_tag"])))
        P("%-22s   bins_tag %s" % ("", json.dumps(a["lead_tag_bins"])))
        P("%-22s   dissection games %d, happens %d, lead_diss %s bins %s" % (
            "", nd, a["diss_happens"], json.dumps(a["lead_diss"]), json.dumps(a["lead_diss_bins"])))

    # ---------------- (b) contrast with wins
    P("\n(b) event by r%d: SS losses / other losses / wins (all, top-five opponents, others)" % H)
    rep["b"] = {}

    def frac(gs, e, before=None):
        n = 0
        for g in gs:
            r = ev_round(pgs[g["key"]], e)
            if r is not None and r <= H and (before is None or r < before(g)):
                n += 1
        return n

    strata = {"all": lambda g: True, "top5": lambda g: g["top5"], "not_top5": lambda g: not g["top5"]}
    for e in EVENTS + NUMERIC:
        row = {}
        for sname, f in strata.items():
            ss = [g for g in SS if f(g)]
            ns = [g for g in NSS if f(g)]
            ww = [g for g in W if f(g)]
            tp, fo, fp = frac(ss, e), frac(ns, e), frac(ww, e)
            tp_early = frac(ss, e, before=lambda g: g["ss_round"])
            ever_w = sum(1 for g in ww if ev_round(pgs[g["key"]], e) is not None)
            row[sname] = {"ss": [tp, len(ss)], "ss_before_tag": tp_early, "other_loss": [fo, len(ns)],
                          "win": [fp, len(ww)], "win_ever": ever_w,
                          "recall": round(tp / len(ss), 3) if ss else None,
                          "recall_before_tag": round(tp_early / len(ss), 3) if ss else None,
                          "precision_ss_vs_win": round(tp / (tp + fp), 3) if tp + fp else None,
                          "precision_loss_vs_win": round((tp + fo) / (tp + fo + fp), 3) if tp + fo + fp else None,
                          "win_rate_of_event": round(fp / len(ww), 3) if ww else None}
        rep["b"][e] = row
        a = row["all"]
        t5 = row["top5"]
        nt = row["not_top5"]
        P("%-22s SS %3d/%d (before tag %3d) other-L %3d/%d  W %3d/%d (ever %3d) | P(SS|ev,vs W) %s  P(L|ev) %s"
          " | top5: SS %d/%d W %d/%d | rest: SS %d/%d W %d/%d" % (
              e, a["ss"][0], a["ss"][1], a["ss_before_tag"], a["other_loss"][0], a["other_loss"][1], a["win"][0],
              a["win"][1], a["win_ever"], a["precision_ss_vs_win"], a["precision_loss_vs_win"],
              t5["ss"][0], t5["ss"][1], t5["win"][0], t5["win"][1], nt["ss"][0], nt["ss"][1], nt["win"][0],
              nt["win"][1]))

    # ---------------- (c) dissection losses: first cause in graph terms
    P("\n(c) dissection losses (v3 vs top five): dissection first-spike round vs graph view")
    rep["c"] = []
    for g in sorted(G, key=lambda g: (g["match_id"], g["map"])):
        d = diss_of(g)
        if not d:
            continue
        pg = pgs[g["key"]]
        drops = [x for x in pg["drops"] if x["cause"] != "no_tile_removed"]
        fd = drops[0] if drops else None
        fd2 = None
        if pg["firsts"].get("conn_drop2"):
            r2 = pg["firsts"]["conn_drop2"]["round"]
            causes = sorted({x["cause"] for x in pg["drops"] if x["round"] <= r2 and x["cause"] != "no_tile_removed"})
            fd2 = {"round": r2, "causes_up_to": causes}
        row = {"key": g["key"], "team": d["team"], "map": g["map"], "diss_round": d["round"],
               "tags": g["tags"], "ss_round": g["ss_round"],
               "top3_spike": ev_round(pg, "top3_spike"), "any_cut_spike": ev_round(pg, "any_cut_spike"),
               "spike_touch": ev_round(pg, "spike_touch"), "spike_kill1": pg["numeric"]["spike_kill1"],
               "first_drop": {"round": fd["round"], "cause": fd["cause"], "from": fd["from"], "to": fd["to"],
                              "gone": fd["gone"][:4]} if fd else None,
               "conn_drop2": fd2, "share_below_0.4": ev_round(pg, "share_below_0.4"),
               "them_conn_lead2": ev_round(pg, "them_conn_lead2"), "cut_turret": ev_round(pg, "cut_turret")}
        diff = []
        if d["round"] is None:
            diff.append("economy map: graph them_conn_lead2 r%s" % row["them_conn_lead2"])
        else:
            if fd and fd["cause"] != "spike":
                diff.append("first drop r%d cause %s" % (fd["round"], fd["cause"]))
            if fd and fd["round"] < d["round"]:
                diff.append("first drop r%d before dissection r%d" % (fd["round"], d["round"]))
            if fd2 and "spike" not in fd2["causes_up_to"]:
                diff.append("conn_drop2 r%d with no spike-covered loss (%s)" % (fd2["round"], fd2["causes_up_to"]))
            s4 = row["share_below_0.4"]
            if s4 is not None and s4 < d["round"]:
                diff.append("share<0.4 r%d before dissection r%d" % (s4, d["round"]))
            if row["any_cut_spike"] is None:
                diff.append("no cut tile ever under spike cover")
        row["differs"] = diff
        rep["c"].append(row)
        P("%-6s %-8s diss r%-4s top3 r%-4s anycut r%-4s touch r%-4s kill1 r%-4s first_drop %s drop2 %s share<.4 r%s"
          " themlead2 r%s | %s" % (
              d["team"], g["map"], d["round"], row["top3_spike"], row["any_cut_spike"], row["spike_touch"],
              row["spike_kill1"], (fd["round"], fd["cause"]) if fd else None,
              (fd2["round"], fd2["causes_up_to"]) if fd2 else None, row["share_below_0.4"], row["them_conn_lead2"],
              "; ".join(diff) or "-"))

    # first-drop cause census in SS losses, other losses and wins (by r200)
    P("\nfirst drop of connected harvesters with a removed tile, by r%d: cause counts" % H)
    rep["first_drop_cause"] = {}
    for nm, gs in (("SS", SS), ("other_loss", NSS), ("win", W)):
        cnt = {}
        for g in gs:
            dr = [x for x in pgs[g["key"]]["drops"] if x["cause"] != "no_tile_removed" and x["round"] <= H]
            c = dr[0]["cause"] if dr else "none_by_r200"
            cnt[c] = cnt.get(c, 0) + 1
        rep["first_drop_cause"][nm] = cnt
        P(nm, len(gs), json.dumps(cnt, sort_keys=True))

    # ---------------- (d) information the numeric tags lack
    P("\n(d) cases")
    rep["d"] = {}
    # d1: spike touches our economy but no cut tile is covered by r200 -> graph says "harmless" ; outcome?
    d1 = {"loss": 0, "win": 0}
    for g in G:
        pg = pgs[g["key"]]
        t = ev_round(pg, "spike_touch")
        c = ev_round(pg, "any_cut_spike")
        if t is not None and t <= H and (c is None or c > H):
            d1[g["result"]] += 1
    rep["d"]["spike_touch_but_no_cut_covered_by_r200"] = d1
    P("spike touches our economy by r200 but no cut tile under spike by r200:", d1)
    # d2: losses without SPIKE_STRANGLE where top3/any cut under spike by r200 and a spike-caused drop by r200
    d2 = []
    for g in NSS:
        pg = pgs[g["key"]]
        c = ev_round(pg, "any_cut_spike")
        sd = [x for x in pg["drops"] if x["cause"] == "spike" and x["round"] <= H]
        if c is not None and c <= H and sd:
            d2.append({"key": g["key"], "map": g["map"], "opp": g["opp_name"], "v": g["version"], "tags": g["tags"],
                       "any_cut_spike": c, "first_spike_drop": sd[0]["round"],
                       "spike_kills_200": len(pg["numeric"]["spike_kill_rounds_200"]),
                       "ti200": pg["numeric"]["ti200"]})
    rep["d"]["non_ss_losses_with_spike_cut_drop"] = d2
    P("losses without SPIKE_STRANGLE that have a cut under spike and a spike-covered chain loss by r200:", len(d2))
    for x in d2:
        P("  ", json.dumps(x))
    # d3: lead of cover over first spike kill (cover is visible before damage)
    lead = []
    for g in SS:
        pg = pgs[g["key"]]
        c, k = ev_round(pg, "any_cut_spike"), pg["numeric"]["spike_kill1"]
        if c is not None and k is not None:
            lead.append(k - c)
    rep["d"]["any_cut_spike_lead_over_first_spike_kill_SS"] = {"q": quart(lead), "bins": bins(lead)}
    P("SS losses: first spike kill round - any_cut_spike round:", quart(lead), bins(lead))
    # d4: weight -- among wins with any_cut_spike by r200, how many get a conn_drop2? vs SS
    d4 = {}
    for nm, gs in (("SS", SS), ("win", W)):
        a = b = 0
        for g in gs:
            pg = pgs[g["key"]]
            c = ev_round(pg, "any_cut_spike")
            if c is not None and c <= H:
                a += 1
                dd = [x for x in pg["drops"] if x["cause"] == "spike" and x["round"] <= H]
                if dd:
                    b += 1
        d4[nm] = {"any_cut_spike_r200": a, "and_spike_covered_drop_r200": b}
    rep["d"]["cover_then_spike_drop"] = d4
    P("any_cut_spike by r200, and a spike-covered chain loss by r200:", d4)
    # d5: numeric spike_kill3 vs graph event in wins (which raises fewer false alarms)
    with open(os.path.join(HERE, "report.json"), "w") as f:
        json.dump(rep, f, indent=1)
    with open(os.path.join(HERE, "report.txt"), "w") as f:
        f.write("$ python3 -I experiments/2026-11-20-graph-features/report.py\n" + "\n".join(out_lines) + "\n")


if __name__ == "__main__":
    main()
