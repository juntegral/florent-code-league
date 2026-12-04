"""Table of econ.jsonl (econ.py output). python3 -I table.py econ.jsonl"""
import json, sys
G = sorted((json.loads(l) for l in open(sys.argv[1])), key=lambda g: g["game"])
for g in G:
    u, t = g["us"], g["them"]
    print("== %-22s %s %s  espk_half200 %d  ourspk_their_half200 %d" % (g["game"], "WIN " if g["win"] else "loss", g["wc"], g["espk_half_200"], g["ospk_half_200"]))
    for tag, x in (("us", u), ("them", t)):
        li = [g["linked"].get(str(r), [None, None])[0 if tag == "us" else 1] for r in (50, 100, 200, 400, 999)]
        print("  %-4s tc %s | hv built %s alive %s linked %s first %s | cash>=hv %d rnds scale200 %d%% bmax %d" % (
            tag, "/".join(str(x["tc"].get(str(r), "-")) for r in (100, 200, 400, 999)),
            "/".join(str(x["hv_by"].get(str(r), "-")) for r in (100, 200, 400, 999)),
            "/".join(str(x["hv_alive"].get(str(r), "-")) for r in (100, 200, 400, 999)),
            "/".join(str(v) for v in li[1:]), x["hv_first6"], x["cash_rounds"], x["scale_pct_200"], x["builders_max"]))
        sp = sorted(x["spent"].items(), key=lambda kv: -kv[1])
        print("       spent %d (r200 %d): %s" % (x["spent_total"], g[tag + "_spent_at"].get("200", 0), " ".join("%s %d" % kv for kv in sp)))
        print("       line lost %s by %s | builder-rounds %s" % (x["line_lost"], x["line_lost_by"], x["builder_rounds"]))
