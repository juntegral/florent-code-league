"""Summarise alarms.json: per row x side counts (fired games / never met / errors), alarm counts, and how often the
breaking side lost the game and lost Ti margin over the next H rounds; then the ranked alarm list."""
import json, sys
from collections import defaultdict
res = json.load(open(sys.argv[1]))
rows = []
for r in res:
    for k in r["status"]:
        rid = k.split("|")[0]
        if rid not in rows:
            rows.append(rid)
print("| row | ★ | us: fired/met/never (games) | us alarms | us alarms: side lost game / Ti margin fell | them: fired/met/never | them alarms | them: side lost game / Ti fell |")
print("|---|---|---|---|---|---|---|---|")
stars = {}
for r in res:
    for a in r["alarms"]:
        stars[a["row"]] = a["stars"]
for rid in rows:
    line = [rid, "★" * stars.get(rid, 0) or "-"]
    for who in ("us", "them"):
        st = [r["status"].get(rid + "|" + who, "") for r in res]
        f = sum(s.startswith("fired") for s in st)
        nf = sum(s.startswith("not fired") for s in st)
        nv = sum(s.startswith("condition never") for s in st)
        er = sum(s.startswith("ERROR") for s in st)
        al = [a for r in res for a in r["alarms"] if a["row"] == rid and a["who"] == who]
        lost = sum(not a["after"]["side_won_game"] for a in al)
        fell = sum(a["after"]["ti_margin_change"] < 0 for a in al)
        line += ["%d/%d/%d%s" % (f, nf, nv, " err%d" % er if er else ""), str(len(al)), "%d / %d" % (lost, fell) if al else "-"]
    print("| " + " | ".join(line) + " |")
errs = [(r["game"], k, v) for r in res for k, v in r["status"].items() if v.startswith("ERROR")]
print("\nerrors:", errs)
