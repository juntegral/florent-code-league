#!/usr/bin/env python3
"""Review of docs/selection-argument-6.md: recounts from scan6_games.jsonl only (no replay is opened).
  python3 -I experiments/2026-11-22-selection-6/review/recount.py > experiments/2026-11-22-selection-6/review/recount.txt
(1) D12PRE by population/version/opponent, and the verdict population top5_holdout (ops/gauntlets.json) on the current policy;
(2) our stock at d12 in D12PRE games (the argument's "stock short" is not one of the four conditions);
(3) the candidate floor: rule tiles (rule_n, replay truth) at d12, and what the value rule lets the bot pay at once [model:
    spike = floor(20 s), harvester = floor(20 s), s + 0.10 a spike; doc:1334, doc:1703, doc:1708];
(4) passive-income spikes over the rest of the game [model, same costs, 2.5 Ti a round, R-PASS-01; candidates not limiting]."""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
S6 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(S6, "..", ".."))
sys.path.insert(0, S6)
import tables6 as T  # noqa: E402
R = T.R
TOP5 = [e["team"] for e in json.load(open(os.path.join(ROOT, "ops", "gauntlets.json")))["sets"]["top5_holdout"]["entries"]]
print("$ python3 -I experiments/2026-11-22-selection-6/review/recount.py")
print("top5_holdout: %s" % TOP5)
now = lambda r: r["tag"] in ("v11", "v4d")
for pop in ("band", "top8"):
    for sel, f in (("all", lambda r: True), ("now", now), ("old", lambda r: not now(r))):
        rs = [r for r in R if r["pop"] == pop and f(r)]
        L = [r for r in rs if not r["won"]]
        tr = [r for r in L if T.trig(r, "D12PRE")]
        print("%s/%s: games %d, lost %d, D12PRE among lost %d (%.0f%%), D12PRE wins %d" % (
            pop, sel, len(rs), len(L), len(tr), 100.0 * len(tr) / max(1, len(L)), sum(1 for r in rs if r["won"] and T.trig(r, "D12PRE"))))
rs = [r for r in R if r["pop"] == "top8" and now(r) and r["opp"] in TOP5]
print("top8/now vs top5_holdout teams: games %d (%s), lost %d, D12PRE %d (%s)" % (
    len(rs), json.dumps({o: sum(1 for r in rs if r["opp"] == o) for o in TOP5}), sum(1 for r in rs if not r["won"]),
    sum(1 for r in rs if T.trig(r, "D12PRE")), json.dumps({o: sum(1 for r in rs if r["opp"] == o and T.trig(r, "D12PRE")) for o in TOP5})))
rs = [r for r in R if r["pop"] == "top8" and now(r)]
print("top8/now D12PRE by opponent: %s" % json.dumps({o: sum(1 for r in rs if r["opp"] == o and T.trig(r, "D12PRE")) for o in sorted(set(r["opp"] for r in rs))}))
print("\n(2) our stock (ammo//2 + voltium) at d12 in D12PRE games")
for pop in ("band", "top8"):
    for sel, f in (("all", lambda r: True), ("now", now)):
        ss = [r["samples"]["d12"] for r in R if r["pop"] == pop and f(r) and T.trig(r, "D12PRE") and "d12" in r["samples"]]
        print("  %s/%s n %d: stock %s | >= 60 (depart_volt): %d | >= 140 (fire_volt): %d | Ti %s" % (
            pop, sel, len(ss), T.q3([s["stock"] for s in ss]), sum(1 for s in ss if s["stock"] >= 60), sum(1 for s in ss if s["stock"] >= 140), T.q3([s["ti"] for s in ss])))
print("\n(3)-(4) the value rule with no cap, D12PRE games [model]")
for pop in ("band", "top8"):
    for sel, f in (("all", lambda r: True), ("now", now)):
        rows = [r for r in R if r["pop"] == pop and f(r) and T.trig(r, "D12PRE") and "d12" in r["samples"]]
        at_once, rest, rn = [], [], []
        for r in rows:
            s = r["samples"]["d12"]
            rn.append(s.get("rule_n", 0))
            sc, ti, k = s["scale"], s["ti"], 0
            while ti >= int(20 * sc) + int(20 * (sc + 0.10)):
                ti -= int(20 * sc)
                sc += 0.10
                k += 1
            at_once.append(k)
            left = r["rounds"] - r["d12"]
            ti2, sc2, k2 = s["ti"] + 2.5 * left, s["scale"], 0
            while ti2 >= int(20 * sc2) + int(20 * (sc2 + 0.10)):
                ti2 -= int(20 * sc2)
                sc2 += 0.10
                k2 += 1
            rest.append(k2)
        print("  %s/%s n %d: rule tiles at d12 %s (0 in %d) | spikes payable at once %s | over the rest of the game on passive income %s (scale +0.1 each)" % (
            pop, sel, len(rows), T.q3(rn), sum(1 for x in rn if x == 0), T.q3(at_once), T.q3(rest)))
print("EXIT lines: none")
