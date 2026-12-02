#!/usr/bin/env python3
"""v133 paired table: per opponent (map, seat), base vs each arm on the same seeds, in OUR seat's terms (us W/L).
Usage: python3 -I sum133.py RES.jsonl [RES2.jsonl ...] [--base v75] [--seeds LO-HI]"""
import json
import sys
from collections import defaultdict


def main():
    files = [a for a in sys.argv[1:] if not a.startswith("--") and a.endswith(".jsonl")]
    base = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "v75"
    lo, hi = map(int, sys.argv[sys.argv.index("--seeds") + 1].split("-")) if "--seeds" in sys.argv else (0, 99)
    g = {}
    for f in files:
        for line in open(f):
            d = json.loads(line)
            if lo <= int(d["seed"]) <= hi and "fail" not in d:
                g[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
    arms = sorted({k[0] for k in g} - {base})
    cells = sorted({k[1:4] for k in g})
    tot = defaultdict(lambda: [0, 0, 0])
    print("| opp (map seat) | arm | seeds | base W | arm W | L->W | W->L | us/op Ti base -> arm | op V base -> arm | op shots base -> arm | deny build | tb/tle/pup |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in cells:
        for a in arms:
            ss = sorted(k[4] for k in g if k[0] == a and k[1:4] == c and (base,) + c + (k[4],) in g)
            if not ss:
                continue
            B = [g[(base,) + c + (s,)] for s in ss]
            A = [g[(a,) + c + (s,)] for s in ss]
            lw = [s for s, b, x in zip(ss, B, A) if not b.get("us_w") and x.get("us_w")]
            wl = [s for s, b, x in zip(ss, B, A) if b.get("us_w") and not x.get("us_w")]
            m = lambda xs, k: round(sum((x.get(k) or 0) for x in xs) / len(xs))  # noqa: E731
            bad = sum((x.get("tb") or 0) + (x.get("tle") or 0) + (x.get("pup_err") or 0) + (1 if x.get("fail") else 0) for x in A)
            badb = sum((x.get("tb") or 0) + (x.get("tle") or 0) + (x.get("pup_err") or 0) + (1 if x.get("fail") else 0) for x in B)
            db = sum((x.get("deny") or {}).get("build", 0) for x in A) / len(A)
            print("| %s %s %s | %s | %s | %d/%d | %d/%d | %s | %s | %d/%d -> %d/%d | %d -> %d | %d -> %d | %.1f | %d / %d |" % (
                c[0].replace("pup:", ""), c[1], c[2], a, "%d-%d" % (ss[0], ss[-1]), sum(1 for x in B if x.get("us_w")), len(B),
                sum(1 for x in A if x.get("us_w")), len(A), ",".join(map(str, lw)) or "-", ",".join(map(str, wl)) or "-",
                m(B, "us_ti"), m(B, "op_ti"), m(A, "us_ti"), m(A, "op_ti"), m(B, "op_v"), m(A, "op_v"),
                m(B, "op_ammo_shots"), m(A, "op_ammo_shots"), db, badb, bad))
            t = tot[a]
            t[0] += len(ss)
            t[1] += len(lw)
            t[2] += len(wl)
    for a, t in sorted(tot.items()):
        print("\n%s: %d pairs, L->W %d, W->L %d" % (a, t[0], t[1], t[2]))


if __name__ == "__main__":
    main()
