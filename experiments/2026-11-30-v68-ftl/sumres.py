"""Compact table of run66.py results: one row per (game, side that is one of our arms): map, seat, arm, opponent, result,
rounds, condition, Ti (ours / theirs), connected Ti harvesters at r100 / r200 (ours), errors / tled / tracebacks (all sides).
Sorted by map, arm, opponent, seat.
  python3 -I sumres.py RES.jsonl [RES ...]"""
import json, sys
OPP = lambda s: s.startswith("px/") or s in ("cur/rusht", "cur/cutt")  # noqa: E731
rows = []
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l)
        for us in "AB":
            th = "B" if us == "A" else "A"
            me, op = r[us], r[th]
            if OPP(me):
                continue
            res = "W" if r.get("winner") == us else "L"
            c = r.get("conn", {}).get(us, {})
            err = r.get("errors") or {}
            bad = "%s/%s/%s" % (sum(len(v) if isinstance(v, (list, dict)) else v for v in err.values()) if isinstance(err, dict) else err,
                                sum((r.get("tled") or {}).values()), r.get("tracebacks"))
            rows.append((r["map"], me, op.replace("px/tfxh_", "TFX").replace("cur/", ""), us,
                         "%-8s %s %-7s vs %-11s %s r%-4s %-5s Ti %5s/%-5s c%s/%s bad %s" % (
                             r["map"], us, me.split("/")[0], op.replace("px/tfxh_", "TFX").replace("cur/", ""), res,
                             r.get("turns"), (r.get("cond") or "")[:5], r.get("ti" + us), r.get("ti" + th),
                             c.get("100"), c.get("200"), bad)))
for x in sorted(rows):
    print(x[-1])
