"""v36 safety summary (scratch S from all.sh): per game W/L, turns, win condition, time-out / traceback lines in stderr,
for the LOG copies the V3 report numbers (errors, max unit-turn us, turns over 10 ms) and the cull lines; for the others
the builder census (census.py: living builders r50..r400, our scale % r100/150/300, Ti r100/200/300, r150 connected Ti
harvesters us/them, builders placed).
  python3 -I experiments/2026-11-29-v36/summ.py S"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import census  # noqa

S = sys.argv[1]


def v3(err, team):
    """(errors, max unit-turn us, turns over 10 ms) from the last V3 report line of each of team's units."""
    last = {}
    for ln in open(err):
        if ln.startswith("V3 {"):
            d = json.loads(ln[3:])
            if d["team"] == team:
                last[d["id"]] = d
    return (sum(d["errors"] for d in last.values()), max([d["max_us"] for d in last.values()] or [0]),
            sum(d["over10"] for d in last.values()))


def row(js, me, tag, log, rep):
    j = json.load(open(js))
    w = j["winner"]
    s = "%-24s %s %4d %-16s" % (tag, "W" if w == me else ("L" if w else "D"), j["turns"], j["win_condition"])
    err = js[:-5] + ".err"
    s += " tmo/tb=%d" % sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE|Traceback", ln, re.I))
    if log:
        e, mx, o10 = v3(err, me)
        s += " err=%d max_us=%d over10=%d culls=%d" % (e, mx, o10, sum(1 for ln in open(err) if " cull [" in ln))
    else:
        c = census.census(rep, me)
        s += " b=%s sc=%s ti=%s c150=%s/%s built=%d" % ("".join(str(x) for x in c["b"]), "/".join(str(x) for x in c["scale"]),
                                                    "/".join(str(x) for x in c["ti"]), c["c150"][0], c["c150"][1], c["built"])
    return s


for js in sorted(glob.glob(os.path.join(S, "err", "*.json"))):
    n = os.path.basename(js)[:-5]
    a, m, seat, sd = n.split("_")
    print(row(js, seat, n, a.endswith("log"), os.path.join(S, "rep", n + ".replay")))
for js in sorted(glob.glob(os.path.join(S, "rush", "*.json"))):
    n = os.path.basename(js)[:-5]
    a, m, seat = n.split("_")
    print(row(js, seat, "rusht:" + n, False, js[:-5] + ".replay"))
