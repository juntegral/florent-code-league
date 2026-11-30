"""Summarise run71 results from the arm's side: python3 -I summ.py OPPS RES.jsonl [RES ...]
OPPS = comma list of opponent folder names (the other seat is the arm). Per game one line; then per (map, arm, opp) wins
and mean Ti; then problems (exit, errors, Tracebacks, TLE, over10)."""
import collections, json, sys
opps = set(sys.argv[1].split(","))
rows = []
for f in sys.argv[2:]:
    for l in open(f):
        if l.strip():
            rows.append(json.loads(l))
agg = collections.defaultdict(list)
bad = []
for r in rows:
    if r["A"] in opps and r["B"] not in opps:
        us, arm, opp = "B", r["B"], r["A"]
    elif r["B"] in opps:
        us, arm, opp = "A", r["A"], r["B"]
    else:
        us, arm, opp = "A", r["A"], r["B"]
    th = "B" if us == "A" else "A"
    if r.get("exit") or "winner" not in r:
        bad.append(("noresult", r))
        continue
    w = r["winner"] == us
    pr = [r.get("tb"), r["err"][us], r["err"][th], r.get("tle"), r["over10"][us], r["over10"][th]]
    if any(pr):
        bad.append((pr, r["map"], r["seed"], r["A"], r["B"]))
    agg[(r["map"], arm, opp)].append((w, r["ti" + us], r["ti" + th], us))
    print("%-9s s%s %s %-6s v %-6s %s r%-4d %-5s Ti %6d/%6d cp %s / %s heal %d/%d hrm %d sg-them %s hit %s %s" % (
        r["map"], r["seed"], us, arm, opp, "W" if w else "L", r["turns"], r["cond"][:5], r["ti" + us], r["ti" + th],
        r.get("cp" + us), r.get("cp" + th), r.get("heal" + us, -1), r.get("heal" + th, -1), r.get("hrm" + us, -1),
        r.get("sg" + th), r.get("hit" + us), r.get("m" + us, {})))
print()
for k, v in sorted(agg.items()):
    print("%-9s %-7s v %-6s %d/%d  mean Ti %6d / %6d  seats %s" % (
        k[0], k[1], k[2], sum(x[0] for x in v), len(v), sum(x[1] for x in v) / len(v), sum(x[2] for x in v) / len(v),
        "".join(("W" if x[0] else "L") + x[3] for x in v)))
print("problems:", bad if bad else 0)
