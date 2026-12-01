"""v100 paired puppet table (us W/L): base and variant gauntlet res.jsonl, per cell seeds 1-6 / 7-12, flips.
  python3 -I pair.py BASE_RES VAR_RES"""
import json
import sys


def load(p):
    out = {}
    for line in open(p):
        r = json.loads(line)
        out[(r["cell"], r["seed"])] = r
    return out


b, v = load(sys.argv[1]), load(sys.argv[2])
cells = sorted({c for c, _ in b} | {c for c, _ in v})
err = 0
for c in cells:
    for lo, hi in ((1, 6), (7, 12)):
        ks = [(c, s) for s in range(lo, hi + 1) if (c, s) in b and (c, s) in v]
        if not ks:
            continue
        wb = sum(b[k]["winner"] == "us" for k in ks)
        wv = sum(v[k]["winner"] == "us" for k in ks)
        lw = sum(b[k]["winner"] != "us" and v[k]["winner"] == "us" for k in ks)
        wl = sum(b[k]["winner"] == "us" and v[k]["winner"] != "us" for k in ks)
        mt = lambda d: sum(d[k]["ti_us"] - d[k]["ti_them"] for k in ks) / len(ks)
        print("%-14s s%d-%d  base %d/%d  var %d/%d  L->W %d  W->L %d  mean Ti margin %+.0f -> %+.0f" % (
            c, lo, hi, wb, len(ks), wv, len(ks), lw, wl, mt(b), mt(v)))
        for k in ks:
            r = v[k]
            err += r["our_tb"] + r["our_tle"] + r["pup_err"] + b[k]["our_tb"] + b[k]["our_tle"]
for c in cells:
    for s in range(1, 13):
        k = (c, s)
        if k in v:
            r = v[k]
            print("  var %-14s s%-2d %s r%-4s %-12s Ti %5s/%-5s" % (c, s, "W" if r["winner"] == "us" else "L", r["turns"],
                                                                   (r["cond"] or "")[:12], r["ti_us"], r["ti_them"]))
print("errors (our tb + tle, puppet errors):", err)
