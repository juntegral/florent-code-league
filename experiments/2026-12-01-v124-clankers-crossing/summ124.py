"""v124 summary (copy of summ120.py): pair base vs ARM by (opp, map, seat, seed) in us terms.
  python3 -I summ120.py RES.jsonl [RES.jsonl ...] --arm C1 [--base base] [--rows]
Per opponent: seeds, base W, arm W, W->L / L->W seeds, identical games (winner, turns, both Ti), corridor mine laid
(median round), corridor kills (games), enemy spikes by my core by r150 (mean), Ti r100 / r150 (mean), Tracebacks, TLE turns."""
import json
import statistics
import sys

args = sys.argv[1:]
arm = args[args.index("--arm") + 1]
base = args[args.index("--base") + 1] if "--base" in args else "base"
files = [a for a in args if a.endswith(".jsonl")]
rows = {}
for f in files:
    for line in open(f):
        d = json.loads(line)
        rows[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
cells = {}
for (us, opp, m, seat, seed), d in rows.items():
    if us != arm:
        continue
    b = rows.get((base, opp, m, seat, seed))
    if b is None:
        continue
    cells.setdefault((opp, m, seat), []).append((seed, b, d))


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs)) if xs else "-"


print("| opp | map seat | seeds | base W | %s W | W->L | L->W | same | cm (arm) | kills | near150 b->a | Ti100 b->a | Ti150 b->a | end Ti us/them b->a | tb | tle |" % arm)
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
bad = 0
for (opp, m, seat), lst in sorted(cells.items()):
    lst.sort()
    wl = [s for s, b, a in lst if b.get("us_w") and not a.get("us_w")]
    lw = [s for s, b, a in lst if not b.get("us_w") and a.get("us_w")]
    same = sum(1 for s, b, a in lst if (b.get("us_w"), b.get("turns"), b.get("us_ti"), b.get("op_ti")) ==
               (a.get("us_w"), a.get("turns"), a.get("us_ti"), a.get("op_ti")))
    cm = [a.get("cm") for s, b, a in lst if a.get("cm") is not None]
    kills = sum(1 for s, b, a in lst if a.get("ck"))
    tb = sum((b.get("tb") or 0) + (a.get("tb") or 0) for s, b, a in lst)
    tle = sum((b.get("tle") or 0) + (a.get("tle") or 0) for s, b, a in lst)
    fail = sum(1 for s, b, a in lst if b.get("fail") or a.get("fail") or b.get("pup_err") or a.get("pup_err"))
    bad += tb + tle + fail
    print("| %s | %s %s | %s | %d/%d | %d/%d | %s | %s | %d/%d | %s | %d | %s->%s | %s->%s | %s->%s | %s/%s->%s/%s | %d | %d%s |" % (
        opp.replace("pup:", "").split("~")[-1], m, seat, ",".join(str(s) for s, _, _ in lst),
        sum(1 for _, b, _ in lst if b.get("us_w")), len(lst), sum(1 for _, _, a in lst if a.get("us_w")), len(lst),
        ",".join(map(str, wl)) or "-", ",".join(map(str, lw)) or "-", same, len(lst),
        int(statistics.median(cm)) if cm else "-", kills,
        mean([b.get("near150") for _, b, _ in lst]), mean([a.get("near150") for _, _, a in lst]),
        mean([b.get("ti100") for _, b, _ in lst]), mean([a.get("ti100") for _, _, a in lst]),
        mean([b.get("ti150") for _, b, _ in lst]), mean([a.get("ti150") for _, _, a in lst]),
        mean([b.get("us_ti") for _, b, _ in lst]), mean([b.get("op_ti") for _, b, _ in lst]),
        mean([a.get("us_ti") for _, _, a in lst]), mean([a.get("op_ti") for _, _, a in lst]), tb, tle,
        " FAIL %d" % fail if fail else ""))
print("bad (tb + tle + fail/pup_err):", bad)
if "--rows" in args:
    for (opp, m, seat), lst in sorted(cells.items()):
        for s, b, a in sorted(lst):
            print(opp, m, seat, s, "base", b.get("us_w"), b.get("cond"), b.get("turns"), b.get("us_ti"), b.get("op_ti"),
                  "| arm", a.get("us_w"), a.get("cond"), a.get("turns"), a.get("us_ti"), a.get("op_ti"), "cm", a.get("cm"),
                  "ck", a.get("ck"))
