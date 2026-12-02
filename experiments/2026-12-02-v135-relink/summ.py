"""Summaries of measure.py rows. python3 -I summ.py ROWS.jsonl [--by opp|map|res|mapseat] [--label L] [--r400]
Per group: games, cut events per game (cause destroyed) by distance band, relinked share, median relink rounds, re-laid
on the same tile share, died-before-relink share, still cut at game end share, spike at cut share, median spike stay,
abandoned Ti harvester-rounds per game (Ti lost = 2.5 x), never-connected Ti harvester-rounds, tc200/tc500/tc_end."""
import json, statistics as st, sys
from collections import defaultdict


def med(x):
    return st.median(x) if x else None


def band(d):
    if d is None:
        return "-"
    return "<=2" if d <= 2 else "3-4" if d <= 4 else "5-8" if d <= 8 else "9+"


def summ(rows, rcap=None):
    g = len(rows)
    ev = []
    for r in rows:
        for e in r["events"]:
            if e["cause"] != "destroyed" or (rcap and e["r"] >= rcap):
                continue
            ev.append((r, e))
    nb = defaultdict(int)
    rel_after, same, died, never, relinked, n_h = [], 0, 0, 0, 0, 0
    spike = sum(1 for _, e in ev if e["spike"])
    stays = [e["spike_stay"] if e["spike_stay"] is not None else (r["turns"] - e["r"]) for r, e in ev if e["spike"]]
    cov_num = cov_den = 0
    free = defaultdict(int)       # Ti harvester-rounds alive, cut, and no enemy spike beside any cut tile, by band
    for r, e in ev:
        nb[band(e["dist"])] += 1
        for h in e["hids"]:
            n_h += 1
            x = e["rel"].get(str(h))
            if x is None:
                never += 1
            elif "died" in x:
                died += 1
            else:
                relinked += 1
                rel_after.append(x["after"])
                same += 1 if x["same_tile"] else 0
            cov_num += e["cov"].get(str(h), 0)
            cov_den += e["dis"].get(str(h), 0)
            if r["harv_ore"].get(h) == "Ti":
                free[band(e["dist"])] += e["dis"].get(str(h), 0) - e["cov"].get(str(h), 0)
    ab = [r["aband_ti"] for r in rows]
    nv = [r["never_ti"] for r in rows]
    return {"games": g, "cuts/g": round(len(ev) / max(1, g), 1),
            "<=2": round(nb["<=2"] / max(1, g), 1), "3-4": round(nb["3-4"] / max(1, g), 1),
            "5-8": round(nb["5-8"] / max(1, g), 1), "9+": round(nb["9+"] / max(1, g), 1),
            "harv_cut": n_h, "relinked": round(relinked / max(1, n_h), 2), "rel_med": med(rel_after),
            "same_tile": round(same / max(1, relinked), 2), "died": round(died / max(1, n_h), 2),
            "never": round(never / max(1, n_h), 2), "spike": round(spike / max(1, len(ev)), 2), "stay_med": med(stays),
            "covered": round(cov_num / max(1, cov_den), 2),
            "aband_ti/g": round(sum(ab) / max(1, g)), "ti_lost/g": round(2.5 * sum(ab) / max(1, g)),
            "never_ti/g": round(sum(nv) / max(1, g)),
            "free<=4/g": round((free["<=2"] + free["3-4"]) / max(1, g)), "free5+/g": round((free["5-8"] + free["9+"]) / max(1, g)),
            "tc200": med([r["tc200"] for r in rows]), "tc500": med([r["tc500"] for r in rows]),
            "tc_end": med([r["tc_end"] for r in rows])}


def main():
    path = sys.argv[1]
    by = sys.argv[sys.argv.index("--by") + 1] if "--by" in sys.argv else None
    rcap = 400 if "--r400" in sys.argv else None
    rows = [json.loads(l) for l in open(path)]
    rows = [r for r in rows if "error" not in r]
    for r in rows:
        r["harv_ore"] = {h["id"]: h["ore"] for h in r["harv"]}
    groups = defaultdict(list)
    for r in rows:
        if by == "opp":
            k = r["opp"]
        elif by == "map":
            k = r["map"]
        elif by == "mapseat":
            k = "%s %s" % (r["map"], r["side"] if r.get("who") != "opp" else ("B" if r["side"] == "A" else "A"))
        elif by == "res":
            k = {1.0: "usW", 0.0: "usL", 0.5: "T"}[r["us"]]
        else:
            k = "all"
        groups[k].append(r)
    keys = None
    for k in sorted(groups):
        s = summ(groups[k], rcap)
        if keys is None:
            keys = list(s)
            print("| group | " + " | ".join(keys) + " |")
            print("|" + "---|" * (len(keys) + 1))
        print("| %s | " % k + " | ".join(str(s[x]) for x in keys) + " |")


if __name__ == "__main__":
    main()
