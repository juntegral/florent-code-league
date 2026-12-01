#!/usr/bin/env python3
"""Usage: python3 -I detail.py OUT_JSON -> every hop chain (TF), builds within 10 rounds after landing, attribution rate."""
import json, sys
o = json.load(open(sys.argv[1]))
na = nh = 0
for g in sorted(o, key=lambda g: (g["map"], g["tf"], g["gid"])):
    na += len(g["tf_h"]); nh += sum(1 for a in g["tf_h"] if a["builder"] is not None)
    rows = []
    for b in g["builders"]:
        for c in b["chains"]:
            rows.append("  b%d(born r%d, %d launchers) chain x%d r%d..r%d %s->%s [d_tf=%d d_us=%d] %s builds10=%s" % (
                b["id"] % 1000, b["born"], b["launchers"], c["n_throws"], c["t_start"], c["land_r"], tuple(c["from"]),
                tuple(c["land"]), c["d_tf"], c["d_us"], c["cls"], ",".join(c["builds10"]) or "-"))
    if rows:
        print("%s TF=%s us=%s %s" % (g["map"], g["tf"], g["us"], g["gid"][:8]))
        print("\n".join(rows))
        th = [a for a in g["tf_h"] if a["thrown"]]
        for a in th:
            print("  thrown harvester r%d %s chain=%s walk_arrive=%s gain=%s" % (a["r"], a["tile"], a.get("chain_cls"), a.get("walk_arrive"), a["gain"]))
print("TF harvesters total %d, attributed to a builder %d" % (na, nh))
