"""Safety jobs: ARM and the base v65 on MAPS, both seats, seeds 1-2, vs v65 / clxt / clxb / rusht / cutt / the TF proxy
(tfx_<map><TF seat> from experiments/2026-11-29-v64-close/mkproxy.py; gotland: tfp), plus the identity games (andoya,
sognefjord, seed 1, vs rusht / cutt). python3 -I mkjobs.py ARM MAPS > jobs.txt"""
import sys
arm, maps = sys.argv[1], sys.argv[2].split(",")
out = []
for a in ("v65", arm):
    for m in maps:
        for s in (1, 2):
            for o in ("v65", "clxt", "clxb", "rusht", "cutt", "tf"):
                if a == "v65" and o == "v65":
                    out.append("%s %d v65 v65" % (m, s))
                    continue
                oa = "tfp" if (o == "tf" and m == "gotland") else ("tfx_%sB" % m if o == "tf" else o)
                ob = "tfp" if (o == "tf" and m == "gotland") else ("tfx_%sA" % m if o == "tf" else o)
                out.append("%s %d %s %s" % (m, s, a, oa))
                out.append("%s %d %s %s" % (m, s, ob, a))
    for m in ("andoya", "sognefjord"):
        for o in ("rusht", "cutt"):
            out.append("%s 1 %s %s" % (m, a, o))
            out.append("%s 1 %s %s" % (m, o, a))
print("\n".join(out))
