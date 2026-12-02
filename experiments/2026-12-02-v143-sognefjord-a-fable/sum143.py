#!/usr/bin/env python3
"""Paired summary of run143 results (us W/L): per opponent and arm, wins, L->W / W->L against the reference arm on the
same (opponent, map, seat, seed), mean Ti collected, mean core-side harvesters lost by r100 (hl100), mean enemy spikes
within Chebyshev 6 of my core by r150 (esp), mean Ti r100, and the front.guard marks fired (games with the mark).
  python3 -I sum143.py RES.jsonl [RES.jsonl ...] [--ref base] [--map M --seat S]"""
import json
import sys

args = sys.argv[1:]
ref = "base"
if "--ref" in args:
    i = args.index("--ref")
    ref = args[i + 1]
    del args[i:i + 2]
rows = []
for f in args:
    for line in open(f):
        o = json.loads(line)
        if o.get("fail"):
            continue
        rows.append(o)
by = {}
for o in rows:
    by[(o["us"], o["opp"], o["map"], o["seat"], int(o["seed"]))] = o
arms = sorted(set(o["us"] for o in rows), key=lambda a: (a != ref, a))
cells = sorted(set((o["opp"], o["map"], o["seat"]) for o in rows))
tot = {}
print("%-34s %-4s %5s %4s %4s %7s %5s %5s %6s  %s" % ("opp map seat", "arm", "W", "L>W", "W>L", "Ti", "hl100", "esp",
                                                        "ti100", "marks (games)"))
for (opp, m, st) in cells:
    for a in arms:
        g = [o for (u, op, mm, ss, sd), o in by.items() if u == a and op == opp and mm == m and ss == st]
        if not g:
            continue
        lw = wl = n = 0
        for o in g:
            b = by.get((ref, opp, m, st, int(o["seed"])))
            if b is None or a == ref:
                continue
            n += 1
            if o["us_w"] and not b["us_w"]:
                lw += 1
            if b["us_w"] and not o["us_w"]:
                wl += 1
        mk = {}
        for o in g:
            for k in (o.get("mk140") or {}):
                if k.startswith("front.guard") and not k.endswith("_r"):
                    mk[k[12:]] = mk.get(k[12:], 0) + 1
        w = sum(1 for o in g if o["us_w"])
        avg = lambda k: sum((o.get(k) or 0) for o in g) / len(g)  # noqa: E731
        esp = sum((o.get("esp") or [0])[0] for o in g) / len(g)
        t = tot.setdefault(a, [0, 0, 0, 0, 0])
        t[0] += len(g)
        t[1] += w
        t[2] += lw
        t[3] += wl
        print("%-34s %-4s %2d/%-2d %4s %4s %7.0f %5.2f %5.2f %6.0f  %s" % (
            "%s %s %s" % (opp.replace("pup:", "")[:24], m[:6], st), a, w, len(g), lw if a != ref else "", wl if a != ref
            else "", avg("us_ti"), avg("hl100"), esp, avg("ti100"), " ".join("%s:%d" % kv for kv in sorted(mk.items()))))
print()
for a, t in tot.items():
    print("%-5s games %d  W %d  L>W %d  W>L %d" % (a, t[0], t[1], t[2], t[3]))
print("tb", sum(o.get("tb", 0) for o in rows), "tle", sum(o.get("tle", 0) for o in rows),
      "pup_err", sum(o.get("pup_err", 0) for o in rows))
