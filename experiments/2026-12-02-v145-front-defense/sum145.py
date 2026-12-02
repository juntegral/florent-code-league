#!/usr/bin/env python3
"""Pair each arm's games with the base's on the same (opp, map, seat, seed) and print the flips (us W/L).
  python3 -I sum145.py RES.jsonl [RES ...] [--ref base] [--cells]
--cells: one row per (map, seat, opp) with base / arm W, turns, Ti and the arm's v145 marks."""
import json
import sys

KEYS = ("front.guard", "race.detach", "pocket.spike")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else "base"
    if ref in args:
        args.remove(ref)
    rows = {}
    bad = 0
    for f in args:
        for line in open(f):
            d = json.loads(line)
            if d.get("fail"):
                bad += 1
                continue
            rows[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
    arms = sorted(set(k[0] for k in rows) - {ref})
    tb = sum(d.get("tb", 0) for d in rows.values())
    tle = sum(d.get("tle", 0) for d in rows.values())
    print("games %d fail %d traceback %d tle %d" % (len(rows), bad, tb, tle))
    for arm in arms:
        lw = wl = same = n = 0
        flips = []
        for k, d in sorted(rows.items()):
            if k[0] != arm:
                continue
            b = rows.get((ref,) + k[1:])
            if b is None:
                continue
            n += 1
            if b["us_w"] and not d["us_w"]:
                wl += 1
                flips.append("W->L " + " ".join(map(str, k[1:])) + " base r%s arm r%s" % (b["turns"], d["turns"]))
            elif d["us_w"] and not b["us_w"]:
                lw += 1
                flips.append("L->W " + " ".join(map(str, k[1:])) + " base r%s arm r%s" % (b["turns"], d["turns"]))
            elif b["turns"] == d["turns"] and b["us_ti"] == d["us_ti"]:
                same += 1
        print("%s: pairs %d  L->W %d  W->L %d  same game %d" % (arm, n, lw, wl, same))
        for f in flips:
            print("   ", f)
        if "--cells" in sys.argv:
            for k, d in sorted(rows.items()):
                if k[0] != arm:
                    continue
                b = rows.get((ref,) + k[1:])
                if b is None:
                    continue
                mk = {m: v for m, v in d.get("mk140", {}).items() if not m.endswith("_r") and m.split()[0] in KEYS}
                print("    %-30s %-10s %s  base %s r%-4s ti%-6s | arm %s r%-4s ti%-6s hl %s->%s %s" % (
                    k[1], k[2], k[3], "W" if b["us_w"] else "L", b["turns"], b["us_ti"], "W" if d["us_w"] else "L",
                    d["turns"], d["us_ti"], b.get("hl100"), d.get("hl100"), mk))


if __name__ == "__main__":
    main()
