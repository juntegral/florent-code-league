#!/usr/bin/env python3
"""What we HAD when each signal first fired, and what we DID afterwards (same games/holdout filter as observe.py; read only).
For each combat game and each signal round t (WALL2, SPIKE, HIT = first core damage, BASH; from analyze2.sig):
  state at t: our titanium, ammo, voltium, builders, harvesters
  response in (t, t+60]: our builder attacks on enemy buildings, our heals, our spikes/gunners/sentinels/barriers/mines placed
     in our half, enemy builders removed, enemy spikes/sentinels/barriers removed in our half
  our titanium at t+60 (unspent stock)
Usage: python3 -I budget.py"""
import json, os, sys, statistics as S
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import observe as O
import analyze2 as A   # prints its tables on import; output of this script starts at the line "[B1]"
print("\n[B1] state at the first round of each signal and our response in the next 60 rounds (medians over games with the signal by r150)")
res = {}
for k in A.war:
    r = A.ob[k]
    path = os.path.join(O.SCRATCH, "%s_game_%s.replay26" % k)
    if O.refused(path, r["map"], None):
        continue
    D = O.decode.decode(path)
    us = r["seat"]; th = "B" if us == "A" else "A"
    cu, ct_ = tuple(r["core_us"]), tuple(r["core_them"])
    fu, ft = O.foot(cu), O.foot(ct_)
    half = lambda p: O.d2f(p, fu) < O.d2f(p, ft)
    rows = D["rounds"]; ev = D["events"]
    tiles = {}
    for e in ev:
        if e[1] == "place" and e[4] != "builder_bot":
            tiles.setdefault((e[5], e[6]), []).append((e[0], e[3], e[4]))
    def owner(p, rr):
        c = [x for x in tiles.get(p, []) if x[0] <= rr]
        return c[-1] if c else None
    for name in ("WALL2", "SPIKE", "HIT", "BASH", "NEAR"):
        t = A.SG[k][name]
        if t is None or t > 150 or t >= len(rows):
            continue
        a = rows[t][us]
        w = [e for e in ev if t < e[0] <= t + 60]
        o = {"ti": a["titanium"], "ammo": a["ammo"], "volt": a["voltium"], "bots": a["kinds"].get("builder_bot", 0),
             "harv": a["kinds"].get("harvester", 0),
             "ti60": rows[min(t + 60, len(rows) - 1)][us]["titanium"],
             "our_attacks": sum(1 for e in w if e[1] == "attack" and e[3] == us and (owner((e[6], e[7]), e[0]) or (0, us))[1] == th),
             "our_heals": sum(1 for e in w if e[1] == "heal" and e[3] == us)}
        for kind in ("spike", "gunner", "sentinel", "barrier", "mine"):
            o["our_" + kind] = sum(1 for e in w if e[1] == "place" and e[3] == us and e[4] == kind and half((e[5], e[6])))
        o["their_bots_removed"] = sum(1 for e in w if e[1] == "remove" and e[3] == th and e[4] == "builder_bot")
        for kind in ("spike", "sentinel", "barrier", "gunner"):
            o["their_%s_removed" % kind] = sum(1 for e in w if e[1] == "remove" and e[3] == th and e[4] == kind and half((e[5], e[6])))
        res.setdefault((r["opponent"], name), []).append(o)
json.dump({"%s|%s" % k: v for k, v in res.items()}, open(os.path.join(H, "budget.json"), "w"))
cols = ["ti", "ammo", "bots", "harv", "ti60", "our_attacks", "our_heals", "our_spike", "our_gunner", "our_sentinel", "our_barrier", "our_mine",
        "their_bots_removed", "their_spike_removed", "their_sentinel_removed", "their_barrier_removed"]
print("  %-22s %-6s %3s " % ("opponent", "signal", "n") + " ".join("%7s" % c[-7:] for c in cols))
for (o, name), v in sorted(res.items()):
    print("  %-22s %-6s %3d " % (o, name, len(v)) + " ".join("%7g" % S.median([x[c] for x in v]) for c in cols))
print("  sums over those games:")
for (o, name), v in sorted(res.items()):
    print("  %-22s %-6s %3d " % (o, name, len(v)) + " ".join("%7d" % sum(x[c] for x in v) for c in cols))
