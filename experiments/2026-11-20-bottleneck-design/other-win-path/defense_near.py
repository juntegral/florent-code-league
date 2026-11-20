#!/usr/bin/env python3
"""Two checks for the BREAK design. Same game set as endings.py (held-out rows skipped, never decoded).
(1) Their turrets NEAR THEIR OWN core: sentinels + gunners within Chebyshev 5 of their core block at r200 and r400
    (a gunner reaches 3 tiles, a sentinel 5, R-TUR-02), per opponent: games with none.
(2) GO without PLACE games (our squad stood at their core and never placed): result, GO round, end round, core
    distance, their core's safe tiles at r100/r200 (assault.jsonl), our titanium stored at GO (rounds row), and the
    modelled kill round if the squad (3 builders, config.py strike.squad) had hit the core from arrival (addressable.kill_round).
Usage: python3 -I experiments/2026-11-20-bottleneck-design/other-win-path/defense_near.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import decode  # noqa: E402
import holdout  # noqa: E402
from addressable import kill_round  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"


def main():
    H = holdout.Holdout(ROOT)
    A = {(r["match_id"], r["game"]): r for r in (json.loads(x) for x in open(os.path.join(HERE, "assault.jsonl")))}
    near = []
    gnp = []
    for line in open(os.path.join(HERE, "links_rows.jsonl")):
        g = json.loads(line)
        if "held_out" in g or g.get("mode") == "eco" or "go" not in g or H.why(g["match_id"], g["map"], g["opponent_id"]):
            continue
        D = decode.decode(os.path.join(SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"])))
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        us = g["seat"]
        th = "B" if us == "A" else "A"
        cx, cy = cores[th]
        N = len(D["rounds"])
        ents = {}
        cps = [200, 400]
        rec = {"opponent": g["opponent"], "won": g["won"]}

        def take(r):
            rec["t%d" % r] = sum(1 for (k, x, y, t) in ents.values() if t == th and k in ("sentinel", "gunner")
                                 and max(max(cx - x, x - cx - 1, 0), max(cy - y, y - cy - 1, 0)) <= 5)
        for e in D["events"]:
            while cps and e[0] > cps[0]:
                take(cps.pop(0))
            if e[1] == "place":
                ents[e[2]] = (e[4], e[5], e[6], e[3])
            elif e[1] == "remove":
                ents.pop(e[2], None)
        while cps and N - 1 >= cps[0]:
            take(cps.pop(0))
        near.append(rec)
        if g["go"] is not None and g.get("place") is None:
            a = A[(g["match_id"], g["game"])]
            ti = D["rounds"][min(g["go"], N - 1)][us]["titanium"]
            kr = kill_round(g["go"], a["dist"], ti, 3)
            gnp.append((g["opponent"], g["map"], "W" if g["won"] else "L", g["go"], N - 1, a["dist"],
                        a["snap"].get("100", {}).get("safe"), a["snap"].get("200", {}).get("safe"), ti, kr,
                        "reach" if (kr is not None and kr + 20 <= N - 1 and not g["won"]
                                    and (a["snap"].get("200", a["snap"].get("100", {})).get("safe", 0) >= 3)) else "-"))
    print("(1) their sentinels+gunners within 5 of THEIR core: per opponent, games alive at r200 with none / r400 with none; median count")
    for o in sorted(set(r["opponent"] for r in near)):
        for c in (200, 400):
            v = sorted(r["t%d" % c] for r in near if r["opponent"] == o and ("t%d" % c) in r)
            if v:
                print("  %-22s r%d n %2d  none in %2d  median %d  max %d" % (o, c, len(v), sum(1 for x in v if x == 0), v[len(v) // 2], v[-1]))
    print("\n(2) GO without PLACE: opponent map result GO end dist safe100 safe200 Ti@GO modelled-kill(k=3) verdict")
    for x in sorted(gnp, key=lambda x: (x[0], x[1], x[3])):
        print("   %-22s %-9s %s go=%-4d end r%-4d dist %2d safe %s/%s ti %-5d kill %-5s %s" % x)
    per = {}
    for x in gnp:
        if x[10] == "reach":
            per[x[0]] = per.get(x[0], 0) + 1
    print("   reachable per opponent: %s  total %d of %d" % (sorted(per.items()), sum(per.values()), len(gnp)))


if __name__ == "__main__":
    main()
