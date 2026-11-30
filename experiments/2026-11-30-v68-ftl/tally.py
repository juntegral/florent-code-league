"""Per map x arm x opponent: wins / games and mean Ti collected (ours), from run66.py results; seats pooled, with the
per-seat result string (A results then B results, seed order). Bad = errors + tled + tracebacks over all rows of that cell.
  python3 -I tally.py RES.jsonl [RES ...]"""
import collections, json, sys
OPP = lambda s: s.startswith("px/") or s in ("cur/rusht", "cur/cutt")  # noqa: E731
cell = collections.defaultdict(list)
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l)
        for us in "AB":
            th = "B" if us == "A" else "A"
            me, op = r[us], r[th]
            if OPP(me):
                continue
            opn = "TFX" if op.startswith("px/") else op.replace("cur/", "").replace("/v65", "")
            err = r.get("errors") or {}
            bad = (sum(len(v) if isinstance(v, (list, dict)) else v for v in err.values()) if isinstance(err, dict) else 0) + \
                sum((r.get("tled") or {}).values()) + (r.get("tracebacks") or 0)
            cell[(r["map"], me.split("/")[0], opn)].append((us, r["seed"], r.get("winner") == us, r.get("ti" + us) or 0, bad))
for k in sorted(cell):
    v = sorted(cell[k])
    s = "".join("W" if x[2] else "L" for x in v)
    print("%-8s %-4s vs %-6s %d/%d %-8s Ti %6d bad %d" % (k[0], k[1], k[2], sum(x[2] for x in v), len(v), s,
                                                         sum(x[3] for x in v) / len(v), sum(x[4] for x in v)))
