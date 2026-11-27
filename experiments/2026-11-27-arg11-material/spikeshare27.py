"""Narrative table of 12.1 (not for decisions): share of our titanium harvesters killed by an enemy spike, per opponent: PKG2 server games (all titanium harvesters;
the ring-complete subset of ni27) against the v20 holdn server games (argument 9) of the same opponent, same seven maps (seat differs for two opponents).
oresund (economy map: ~740 one-round harvesters per game) is left out. Harvesters counted: every titanium-ore harvester of ours that was ever placed, and those placed by r150; spike death = truth.py losstag rule (lib27.Game.spike_death).
  python3 -I experiments/2026-11-27-arg11-material/spikeshare27.py > spikeshare27.md  (also spikeshare27.json)"""
import json, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
import lib27 as L  # noqa: E402

TEAMS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]


def count(g, path):
    if g["map"] == "oresund":
        return Counter()   # economy map: the bot cycles one-round harvesters (737 of 746 per game), no ring, no spike scene; left out
    assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
    G = L.Game(g, path, None)
    c = Counter()
    for (x, y), recs in G.T.blds.items():
        if G.T.env(x, y) != "ore_titanium":
            continue
        for h in recs:
            if h[2] == "harvester" and h[3] == G.us:
                c["ti_harvesters"] += 1
                sd = G.spike_death(h, (x, y))
                c["spike_deaths"] += bool(sd)
                if h[0] <= 150:
                    c["ti_harvesters_r150"] += 1
                    c["spike_deaths_r150"] += bool(sd and sd["r_death"] <= 150)
                    if sd and sd["r_death"] > 150:
                        c["spike_deaths_after_r150_of_r150_born"] += 1
    return c


def main():
    print("$ python3 -I experiments/2026-11-27-arg11-material/spikeshare27.py > experiments/2026-11-27-arg11-material/spikeshare27.md\n")
    gs, _ = common.load27()
    g9, _ = common.c9.load9()
    g9 = [g for g in g9 if g["arm"] == "holdn"]
    A = defaultdict(Counter)
    B = defaultdict(Counter)
    for g in gs:
        A[g["team"]].update(count(g, g["path"]))
    for g in g9:
        B[g["team"]].update(count(g, g["path"]))
    ring = defaultdict(Counter)
    for r in json.load(open(os.path.join(HERE, "ni27.json"))):
        if r.get("complete"):
            ring[r["team"]]["complete"] += 1
            ring[r["team"]]["complete_spike"] += bool(r["spike_death"])
    print("| opponent | PKG2: Ti harvesters / spike-killed | PKG2 born <= r150 / spike-killed (any time) | PKG2 ring-complete / spike-killed | v20: Ti harvesters / spike-killed | v20 born <= r150 / spike-killed |")
    print("|---|---|---|---|---|---|")
    tot = [Counter(), Counter(), Counter()]
    for t in TEAMS:
        a, b, r = A[t], B[t], ring[t]
        print("| %s | %d / %d | %d / %d | %d / %d | %d / %d | %d / %d |" % (t, a["ti_harvesters"], a["spike_deaths"], a["ti_harvesters_r150"], a["spike_deaths_r150"] + a["spike_deaths_after_r150_of_r150_born"],
              r["complete"], r["complete_spike"], b["ti_harvesters"], b["spike_deaths"], b["ti_harvesters_r150"], b["spike_deaths_r150"] + b["spike_deaths_after_r150_of_r150_born"]))
        tot[0].update(a); tot[1].update(b); tot[2].update(r)
    a, b, r = tot
    print("| all | %d / %d | %d / %d | %d / %d | %d / %d | %d / %d |" % (a["ti_harvesters"], a["spike_deaths"], a["ti_harvesters_r150"], a["spike_deaths_r150"] + a["spike_deaths_after_r150_of_r150_born"],
          r["complete"], r["complete_spike"], b["ti_harvesters"], b["spike_deaths"], b["ti_harvesters_r150"], b["spike_deaths_r150"] + b["spike_deaths_after_r150_of_r150_born"]))
    json.dump({"pkg2": {t: dict(A[t]) for t in TEAMS}, "v20": {t: dict(B[t]) for t in TEAMS}, "ring_complete": {t: dict(ring[t]) for t in TEAMS}}, open(os.path.join(HERE, "spikeshare27.json"), "w"), indent=1)
    print("EXIT 0")


if __name__ == "__main__":
    main()
