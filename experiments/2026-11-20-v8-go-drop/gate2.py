#!/usr/bin/env python3
"""Second look at the no-GO combat games whose stock reached 60 (gate.jsonl): in how many rounds did the stock gate
(ammo//2 + voltium >= 60, bots/v8/strike.py:80) hold AT THE SAME TIME as titanium >= need_ti at the scale rebuilt from
entity counts (strike.py:10-20, 83; the income*travel term is left out, so this is the stricter titanium test) and >= 2
builder bots alive (strike.py:89 needs >= 2 candidates; pulsing/culled builders are not visible in the replay)?
Usage: python3 -I experiments/2026-11-20-v8-go-drop/gate2.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate  # noqa: E402


def main():
    rows = [json.loads(x) for x in open(os.path.join(HERE, "gate.jsonl")) if x.strip()]
    for g in rows:
        if g["go"] is not None or g["first_stock60"] is None:
            continue
        D = gate.decode.decode(os.path.join(gate.SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"])))
        me = g["seat"]
        both = []
        stock_rounds = 0
        min_short = None
        for rr in D["rounds"]:
            p = rr[me]
            stock = p["ammo"] // 2 + p["voltium"]
            if stock < 60:
                continue
            stock_rounds += 1
            sc = 100 + sum(gate.SCALE.get(k, 0) * v for k, v in p["kinds"].items())
            short = gate.need_ti(sc) - p["titanium"]
            min_short = short if min_short is None else min(min_short, short)
            if short <= 0 and p["kinds"].get("builder_bot", 0) >= 2:
                both.append(rr["r"])
        print("v%d %-22s %-9s %s turns %4d won %-5s | rounds with stock>=60: %4d | with also ti>=need and >=2 builders: "
              "%4d (first %s) | min titanium shortfall while stock>=60: %s" % (
                  g["our_version"], g["opponent"], g["map"], g["seat"], g["turns"], g["won"], stock_rounds, len(both),
                  both[0] if both else "-", None if min_short is None else round(min_short)))


if __name__ == "__main__":
    main()
