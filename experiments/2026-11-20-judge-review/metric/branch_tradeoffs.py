#!/usr/bin/env python3
"""What do local_guard / home_clear trade away that the judge's metric set does not measure? Spike cell only
(experiments/2026-11-20-judge, cell spike_chain_core<r80, 23 games). Reads the judge's own local branch replays
(scratch judge/<gid>/R<R>/{none,local_guard,home_clear}.replay26; these are local games of bots/_judge against the
puppet of a decodable server game) and measures over (R, R+25] (window = judge.H):
  ti_coll      our titanium_collected change (absolute; the judge only has the share)
  d_stock      our titanium stock change
  outflow      ti_coll - d_stock = titanium spent minus passive income (passive income is the same in both arms, so the
               paired difference of outflow is the paired difference of spending)
  harv/bots/conv/spike/ents at R+25  our harvester, builder, conveyor, spike counts and all our entities (core excluded)
  placed       our entities placed in the window (all kinds; and harvesters, conveyors, spikes separately)
  heals        our heal events in the window
  losses       the judge's losses (removed after damage), and the same split by kind
  enemy_lost   enemy entities removed in the window
  value        model: our stock + base cost of our live entities at R+25 (base costs docs/florent-docs.md:1366-1376,
               scale ignored), minus the same at R
Paired differences (alternative - baseline) with mean, 95 % t interval and sign-flip p (situations.signflip_p).
  python3 -I experiments/2026-11-20-judge-review/metric/branch_tradeoffs.py > branch_tradeoffs.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import holdout  # noqa: E402
import judge  # noqa: E402
import situations  # noqa: E402

WORK = os.path.join(judge.SCR, "judge")
BASE_COST = {"builder_bot": 30, "harvester": 20, "conveyor": 3, "splitter": 6, "barrier": 3, "gunner": 20,
             "sentinel": 30, "launcher": 20, "spike": 20, "mine": 6}
ARMS = ("none", "local_guard", "home_clear")


def measure(path, us, R, h=judge.H):
    D = decode.decode(path)
    rows = D["rounds"]
    them = "B" if us == "A" else "A"
    r2 = min(R + h, len(rows) - 1)
    a, b = rows[R][us], rows[r2][us]
    dmg = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[2], set()).add(e[0])
    m = {"h": r2 - R, "ti_coll": b["titanium_collected"] - a["titanium_collected"],
         "d_stock": b["titanium"] - a["titanium"]}
    m["outflow"] = m["ti_coll"] - m["d_stock"]
    k2 = b["kinds"]
    m["harv"] = k2.get("harvester", 0)
    m["bots"] = k2.get("builder_bot", 0)
    m["conv"] = k2.get("conveyor", 0)
    m["spike"] = k2.get("spike", 0)
    m["ents"] = sum(v for k, v in k2.items() if k != "core")
    val = lambda row: row["titanium"] + sum(BASE_COST.get(k, 0) * v for k, v in row["kinds"].items())  # noqa: E731
    m["value"] = val(b) - val(a)
    win = [e for e in D["events"] if R < e[0] <= r2]
    placed = [e for e in win if e[1] == "place" and e[3] == us]
    m["placed"] = len(placed)
    for k in ("harvester", "conveyor", "spike", "builder_bot"):
        m["placed_" + k] = sum(1 for e in placed if e[4] == k)
    m["heals"] = sum(1 for e in win if e[1] == "heal" and e[3] == us)
    lost = [e for e in win if e[1] == "remove" and e[3] == us and e[4] != "core"
            and (e[0] in dmg.get(e[2], ()) or e[0] - 1 in dmg.get(e[2], ()))]
    m["losses"] = len(lost)
    for k in ("conveyor", "harvester", "builder_bot", "spike"):
        m["lost_" + k] = sum(1 for e in lost if e[4] == k)
    m["lost_other"] = m["losses"] - sum(m["lost_" + k] for k in ("conveyor", "harvester", "builder_bot", "spike"))
    m["enemy_lost"] = sum(1 for e in win if e[1] == "remove" and e[3] == them and e[4] != "core")
    return m


def tint(d):
    n = len(d)
    mu = sum(d) / n
    if n < 2:
        return mu, mu, mu
    sd = (sum((x - mu) ** 2 for x in d) / (n - 1)) ** 0.5
    t = judge.T975.get(n - 1, 1.96) if hasattr(judge, "T975") else 2.0
    return mu, mu - t * sd / n ** 0.5, mu + t * sd / n ** 0.5


def main():
    cells = json.load(open(os.path.join(ROOT, "experiments", "2026-11-20-judge", "cells_chosen.json")))
    games = [c for c in cells if c["cell"] == judge.SPIKE_CELL][0]["games"]
    H = holdout.Holdout()
    rows = []
    for gid, R in games:
        gi = judge.game_info(gid)
        if H.why(gi["match_id"], gi["map"], gi["opp_id"]):
            print("SKIP held out", gid)
            continue
        d = os.path.join(WORK, gid, "R%d" % R)
        row = {"gid": gid, "R": R, "opponent": gi["opponent"], "map": gi["map"]}
        for arm in ARMS:
            p = os.path.join(d, arm + ".replay26")
            row[arm] = measure(p, gi["us"], R) if os.path.exists(p) else None
        rows.append(row)
    with open(os.path.join(HERE, "branch_tradeoffs.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    # consistency with the judge's own rows (losses)
    jr = {}
    for l in open(os.path.join(ROOT, "experiments", "2026-11-20-judge", "rows.jsonl")):
        x = json.loads(l)
        if x["cell"] == judge.SPIKE_CELL:
            jr[(x["gid"], x["alt"])] = x
    mism = sum(1 for r in rows for a in ("local_guard", "home_clear")
               if r[a] and jr[(r["gid"], a)]["alt_m"]["losses"] != r[a]["losses"])
    mism += sum(1 for r in rows if r["none"] and jr[(r["gid"], "local_guard")]["base"]["losses"] != r["none"]["losses"])
    print("games %d; losses equal to judge rows.jsonl except %d" % (len(rows), mism))
    keys = ["losses", "lost_conveyor", "lost_harvester", "lost_builder_bot", "lost_spike", "lost_other", "ti_coll",
            "d_stock", "outflow", "value", "harv", "bots", "conv", "spike", "ents", "placed", "placed_harvester",
            "placed_conveyor", "placed_spike", "placed_builder_bot", "heals", "enemy_lost"]
    base = [r["none"] for r in rows if r["none"]]
    print("\nbaseline (= server game) means over the window:")
    print("  " + ", ".join("%s %.2f" % (k, sum(b[k] for b in base) / len(base)) for k in keys))
    for a in ("local_guard", "home_clear"):
        print("\n== %s - baseline, paired over %d games: mean [95%% t interval] sign-flip p; counts of games with diff >0, <0, =0" %
              (a, sum(1 for r in rows if r[a] and r["none"])))
        for k in keys:
            d = [r[a][k] - r["none"][k] for r in rows if r[a] and r["none"]]
            mu, lo, hi = tint(d)
            p = situations.signflip_p(d)
            print("  %-18s %+8.2f [%+8.2f, %+8.2f]  p %.4f  (+ %d, - %d, 0 %d)" %
                  (k, mu, lo, hi, p, sum(1 for x in d if x > 0), sum(1 for x in d if x < 0), sum(1 for x in d if x == 0)))
    print("\nper game (local_guard - baseline): gid R | dlosses dti_coll doutflow dplaced dharv@R+25 dbots@R+25 dheals "
          "dvalue")
    for r in rows:
        if r["local_guard"] and r["none"]:
            g, n = r["local_guard"], r["none"]
            print("  %s R%-3d %-20s | %+3d %+5d %+5d %+3d %+2d %+2d %+4d %+5d" %
                  (r["gid"][:10], r["R"], r["opponent"][:20], g["losses"] - n["losses"], g["ti_coll"] - n["ti_coll"],
                   g["outflow"] - n["outflow"], g["placed"] - n["placed"], g["harv"] - n["harv"], g["bots"] - n["bots"],
                   g["heals"] - n["heals"], g["value"] - n["value"]))


if __name__ == "__main__":
    main()
