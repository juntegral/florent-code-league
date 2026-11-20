#!/usr/bin/env python3
"""Step 3: per-round series of both sides, the first departure from the expectation (rule.py A) and the turning round
(rule.py B) of each selected game. Refuses a game without its expectation file (expect/<label>.json).

Writes games/<label>/series.tsv (every round), games/<label>/summary.json, and prints a table every 10 rounds.
Usage: python3 -I experiments/2026-11-20-replay-reading/read_game.py [G1 ...]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402
import rule  # noqa: E402

PH = {None: "-", 0: "PREP", 1: "GO", 2: "PLACE", 3: "FIRE"}


def read(g):
    lab = g["label"]
    ep = os.path.join(rr.HERE, "expect", lab + ".json")
    if not os.path.isfile(ep):
        return None
    exp = json.load(open(ep))
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    tp = rule.turning(s)
    dep, notc = rule.departure(s, ms, exp)
    return s, ms, tp, dep, notc, exp


def main():
    want = sys.argv[1:]
    for g in rr.selection():
        lab = g["label"]
        if want and lab not in want:
            continue
        out = read(g)
        if out is None:
            print("%s: no expectation file; not read" % lab)
            continue
        s, ms, tp, dep, notc, exp = out
        d = os.path.join(rr.HERE, "games", lab)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "series.tsv"), "w") as fh:
            fh.write("r\tphase\tstock\tS\tD_rate\tD_conn\tD_value\tD_core\tD_ticum\t" + "\t".join(
                "%s_%s" % (sd, k) for sd in ("us", "them") for k in ("res", "ti_coll", "v_coll", "ti", "conn", "conn_v", "harv", "value", "core", "builders", "tur")) + "\n")
            for o, S, D in zip(s["rows"], tp["S"], tp["D"]):
                cells = [o["r"], PH[o["phase"]], o["stock"], S, D["rate"], D["conn"], D["value"], D["core"], D["ticum"]]
                for sd in ("us", "them"):
                    t = o[sd]
                    cells += [t["res"], t["ti_coll"], t["v_coll"], t["ti"], t["conn"], t["conn_v"], t["harv"], t["value"], t["core"],
                              t["builders"], ",".join("%s%d" % (k[:2], v) for k, v in sorted(t["tur"].items())) or "-"]
                fh.write("\t".join(str(c) for c in cells) + "\n")
        summ = {"label": lab, "gid": g["gid"], "opponent": g["opponent"], "map": g["map"], "us": g["us"], "won": g["won"],
                "win_condition": s["win_condition"], "turns": s["turns"], "milestones": ms, "bounds": exp["bounds"],
                "departures": dep, "events_not_counted": notc, "first_departure": dep[0] if dep else None,
                "turning": tp["T"], "turning_per_indicator": tp["per"], "flags": tp["flags"], "n_ref": exp["n_ref"]}
        with open(os.path.join(d, "summary.json"), "w") as fh:
            json.dump(summ, fh, indent=1, sort_keys=True)
        print("=" * 110)
        print("%s  %s  %s  seat %s  %s  %s  %d rounds" % (lab, g["opponent"], g["map"], g["us"], "WIN" if g["won"] else "LOSS",
                                                        s["win_condition"], s["turns"]))
        print("milestones (round; bound of plan wins):  " + "  ".join("%s %s (%s)" % (k, ms[k], exp["bounds"].get(k)) for k in rr.MILESTONES if k in ms))
        print("departures: %s" % ("; ".join("r%d %s" % (r, t) for r, k, t in dep) or "none"))
        if notc:
            print("events not counted as departures: %s" % notc)
        print("first departure: %s" % ("r%d (%s)" % (dep[0][0], dep[0][1]) if dep else "none"))
        print("TURNING ROUND (composite): %s   per indicator: %s   flags: %s" % (tp["T"], tp["per"], tp["flags"] or "clear"))
        print("%4s %-5s %5s %2s | %5s %4s %5s %5s %6s | us: %5s %4s %2s/%2s %5s %4s %2s %-12s | them: %5s %4s %2s/%2s %5s %4s %2s %s" % (
            "r", "phase", "stock", "S", "Drate", "Dcon", "Dval", "Dcore", "Dticum", "res", "ti", "cn", "hv", "value", "core", "b", "turrets",
            "res", "ti", "cn", "hv", "value", "core", "b", "turrets"))
        N = s["turns"]
        marks = set(range(0, N, 10)) | {N - 1}
        if tp["T"] is not None:
            marks |= {tp["T"], max(0, tp["T"] - 1)}
        if dep:
            marks.add(dep[0][0])
        for r in sorted(marks):
            if r >= N:
                continue
            o, S, D = s["rows"][r], tp["S"][r], tp["D"][r]
            u, t = o["us"], o["them"]
            tu = lambda x: ",".join("%s%d" % (k[:2], v) for k, v in sorted(x["tur"].items())) or "-"   # noqa: E731
            tag = (" <T" if r == tp["T"] else "") + (" <dep" if dep and r == dep[0][0] else "")
            print("%4d %-5s %5d %2d | %5d %4d %5d %5d %6d | us: %5d %4d %2d/%2d %5d %4d %2d %-12s | them: %5d %4d %2d/%2d %5d %4d %2d %s%s" % (
                r, PH[o["phase"]], o["stock"], S, D["rate"], D["conn"], D["value"], D["core"], D["ticum"],
                u["res"], u["ti"], u["conn"], u["harv"], u["value"], u["core"], u["builders"], tu(u),
                t["res"], t["ti"], t["conn"], t["harv"], t["value"], t["core"], t["builders"], tu(t), tag))


if __name__ == "__main__":
    main()
