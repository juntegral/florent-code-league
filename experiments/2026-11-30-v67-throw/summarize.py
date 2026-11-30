"""Per arm (the non-opponent folder of each game): games, wins, and per game the arm's seat, the opponent, result, end Ti
both sides, arm's Ti at r200, harvesters at r150, conveyors lost by r200, enemy builders its mines killed, land marks;
then the safety sums (errors, tracebacks, TLE turns, slowest turn).
  python3 -I summarize.py RES.jsonl [RES.jsonl ...] [--brief]"""
import json
import sys

OPP = ("thx", "rusht", "cutt", "v65", "base")
brief = "--brief" in sys.argv
rows = []
for fn in [a for a in sys.argv[1:] if not a.startswith("--")]:
    rows += [json.loads(l) for l in open(fn) if l.strip()]
arms = {}
bad = 0
for o in rows:
    if "winner" not in o:
        bad += 1
        print("FAIL", o)
        continue
    a, b = o["A"], o["B"]
    if a.startswith(OPP) and not b.startswith(OPP):
        seat, arm, opp = "B", b, a
    elif b.startswith(OPP) and not a.startswith(OPP):
        seat, arm, opp = "A", a, b
    else:
        seat, arm, opp = "A", a, b      # arm vs arm or opp vs opp: seat A is the arm
    e = "B" if seat == "A" else "A"
    w = o["winner"] == seat
    arms.setdefault(arm, []).append((o["map"], o["seed"], seat, opp, w, o))
for arm, g in sorted(arms.items()):
    n = len(g)
    k = sum(1 for x in g if x[4])
    err = sum(x[5]["err"]["A"] + x[5]["err"]["B"] + x[5].get("tb", 0) for x in g)
    tle = sum(x[5]["tle"]["A"] + x[5]["tle"]["B"] for x in g)
    mx = max(max(x[5]["maxus"].values()) for x in g)
    print("== %s: %d/%d won, errors %d, tle %d, max turn %d us" % (arm, k, n, err, tle, mx))
    if brief:
        continue
    for m, s, seat, opp, w, o in sorted(g, key=lambda x: (x[0], x[3], x[2], x[1])):
        e = "B" if seat == "A" else "A"
        mk = o["marks"][seat]
        print("  %-10s s%s %s vs %-20s %s %-5s %4d  Ti %6d/%6d  t200 %5d/%5d  h150 %2d/%2d  conv %2d/%2d  mk %d/%d  land %d seen %d thr %d spk %d%s" % (
            m, s, seat, opp, "W" if w else "L", (o["cond"] or "")[:5], o["rounds"], o["ti_" + seat], o["ti_" + e],
            o["t200_" + seat], o["t200_" + e], o["h150_" + seat], o["h150_" + e], o["conv_lost200"][seat],
            o["conv_lost200"][e], o["mine_kills"][seat], o["mine_kills"][e], mk.get("land.mines mine", 0),
            mk.get("land.mines seen", 0), mk.get("throw.raid throw", 0), mk.get("throw.raid spike", 0),
            " BAD" if mk.get("bad=") else ""))
print("failed runs", bad)
