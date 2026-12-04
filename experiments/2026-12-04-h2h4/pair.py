"""Paired W-L of the H2/H4 set and the HEAD set on the games both have: python3 -I pair.py H_LOG BASE_LOG"""
import sys


def rows(p):
    out = {}
    for line in open(p):
        f = line.split()
        if len(f) > 2 and not line.startswith("SUM"):
            out[f[0]] = line.strip()
    return out


h, b = rows(sys.argv[1]), rows(sys.argv[2])
ks = [k for k in h if k in b]
wh = sum(h[k].split()[1] == "W" for k in ks)
wb = sum(b[k].split()[1] == "W" for k in ks)
print("paired games %d: H2+H4 %d-%d, HEAD %d-%d" % (len(ks), wh, len(ks) - wh, wb, len(ks) - wb))
for k in ks:
    if h[k].split()[1] != b[k].split()[1]:
        print("differs  H: %s\n      HEAD: %s" % (h[k], b[k]))
for name, d in (("H2+H4", h), ("HEAD", b)):
    bad = [v for v in d.values() if "tb=0 tle=0" not in v]
    print("%s games %d, W %d, not clean (tb/tle/FAIL) %d" % (name, len(d), sum(v.split()[1] == "W" for v in d.values()),
                                                             len(bad)))
    for v in bad:
        print("   ", v)
