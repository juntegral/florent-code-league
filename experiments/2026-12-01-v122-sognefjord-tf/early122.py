#!/usr/bin/env python3
"""v122: early-round events of one replay (docs/build-v122-sognefjord-tf-2026-12-01.md).
Usage: python3 -I early122.py REPLAY UPTO [FROM]
Prints placements / removals / damage / mine events in rounds FROM..UPTO, every builder's path, and per 5 rounds each
team's Ti stock, Ti collected and harvesters."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    rep, upto = sys.argv[1], int(sys.argv[2])
    lo = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    d = D.decode(rep, with_entities=True)
    life = {l["id"]: l for l in d["lifetimes"]}
    print("winner", d["result"]["winner"], d["result"]["win_condition"], d["result"]["turns"])
    for e in d["events"]:
        if e[0] > upto:
            break
        if e[0] < lo:
            continue
        if e[1] == "place" and e[4] != "builder_bot":
            print("r%d %s place %s (%d,%d)" % (e[0], e[3], e[4], e[5], e[6]))
        elif e[1] == "remove":
            L = life.get(e[2], {})
            print("r%d remove %s %s %s" % (e[0], L.get("team"), L.get("kind"), e[2:]))
        elif e[1] in ("damage", "mine", "pit_fall"):
            print("r%d %s %s" % (e[0], e[1], e[2:]))
    for l in sorted(d["lifetimes"], key=lambda l: l["born"]):
        if l["kind"] == "builder_bot" and l["born"] <= upto:
            p = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", []) if lo <= q[0] <= upto]
            print(l["team"], l["id"], "born", l["born"], "died", l["died"], " ".join("r%d(%d,%d)" % q for q in p))
    for r in range(lo, min(upto, len(d["rounds"]) - 1) + 1, 5):
        row = d["rounds"][r]
        print(r, {t: (row[t]["titanium"], row[t]["titanium_collected"], row[t].get("harvesters"), row[t].get("core_hp"))
                  for t in "AB"})


if __name__ == "__main__":
    main()
