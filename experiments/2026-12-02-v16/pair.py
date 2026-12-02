"""Paired comparison of two run_set.py outputs (same maps, seats, opponents, seeds).
  python3 -I experiments/2026-12-02-v16/pair.py BASE_OUT ARM_OUT
Prints the games that flipped (L->W, W->L), wins per opponent for both, net = L->W - W->L, tracebacks / TLE in the arm,
and the mean of our / their titanium collected over the pairs."""
import os
import sys


def load(d):
    out = {}
    for ln in open(os.path.join(d, "results.txt")):
        f = ln.split()
        if len(f) < 2:
            continue
        g = {"w": f[1] == "W", "line": ln.strip()}
        if len(f) >= 6 and f[2] != "tb=0":
            try:
                g["us"], g["them"], g["turns"] = int(f[4]), int(f[5]), int(f[3])
            except ValueError:
                pass
        g["tb"] = int(ln.split("tb=")[1].split()[0]) if "tb=" in ln else 0
        g["tle"] = int(ln.split("tle=")[1].split()[0]) if "tle=" in ln else 0
        g["fail"] = "FAIL" in ln
        out[f[0]] = g
    return out


a, b = load(sys.argv[1]), load(sys.argv[2])
keys = sorted(set(a) & set(b))
lw = [k for k in keys if not a[k]["w"] and b[k]["w"]]
wl = [k for k in keys if a[k]["w"] and not b[k]["w"]]
for k in lw:
    print("L->W", k, "| base", a[k]["line"].split(None, 2)[2], "| arm", b[k]["line"].split(None, 2)[2])
for k in wl:
    print("W->L", k, "| base", a[k]["line"].split(None, 2)[2], "| arm", b[k]["line"].split(None, 2)[2])
opps = sorted({k.rsplit("_", 2)[1] for k in keys})
for o in opps:
    ks = [k for k in keys if k.rsplit("_", 2)[1] == o]
    print("%-6s base %2d-%2d  arm %2d-%2d" % (o, sum(a[k]["w"] for k in ks), len(ks) - sum(a[k]["w"] for k in ks),
                                             sum(b[k]["w"] for k in ks), len(ks) - sum(b[k]["w"] for k in ks)))
nb = sum(b[k]["w"] for k in keys)
na = sum(a[k]["w"] for k in keys)
tb = sum(b[k]["tb"] for k in keys)
tle = sum(b[k]["tle"] for k in keys)
fail = sum(b[k]["fail"] for k in keys)
ti = [(a[k].get("us"), a[k].get("them"), b[k].get("us"), b[k].get("them")) for k in keys]
ti = [t for t in ti if None not in t]
if ti:
    n = float(len(ti))
    print("Ti collected mean: base us %.0f them %.0f | arm us %.0f them %.0f (n=%d)" % (
        sum(t[0] for t in ti) / n, sum(t[1] for t in ti) / n, sum(t[2] for t in ti) / n, sum(t[3] for t in ti) / n, n))
print("pairs=%d base %d-%d arm %d-%d  L->W %d W->L %d net %+d  arm tb=%d tle=%d fail=%d" % (
    len(keys), na, len(keys) - na, nb, len(keys) - nb, len(lw), len(wl), len(lw) - len(wl), tb, tle, fail))
