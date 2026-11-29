"""v40 safety summary (scratch S from all.sh; the v37 summary with the cut set): per game W/L, turns, win condition, Traceback/time-out lines in stderr; from
the replay: first home turret (my gunner/sentinel within Chebyshev 8 of my core) round, first line loss (my conveyor,
splitter or harvester killed by an enemy spike/turret/builder, cutlib.Ctx.cause), r150 connected Ti harvesters us/them
(experiments/2026-11-29-v35b/ledger.py); for the LOG copies the V3 report numbers (errors, max unit-turn us, over 10 ms).
  python3 -I experiments/2026-11-29-v40/summ.py S"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v35b"))
import ledger  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-cut-count"))
import cutlib as CL  # noqa: E402
S = sys.argv[1]


def v3(err, team):
    last = {}
    for ln in open(err):
        if ln.startswith("V3 {"):
            d = json.loads(ln[3:])
            if d["team"] == team:
                last[d["id"]] = d
    return (sum(d["errors"] for d in last.values()), max([d["max_us"] for d in last.values()] or [0]),
            sum(d["over10"] for d in last.values()))


def facts(rep, T):
    ctx = CL.Ctx(rep)
    core = ctx.core[T]
    cd = lambda l: min(CL.cheb((l["x"], l["y"]), q) for q in core)
    ht = min([l["born"] for l in ctx.life if l["team"] == T and l["kind"] in ("gunner", "sentinel") and cd(l) <= 8] or [None], key=lambda x: x or 10 ** 9)
    fl = None
    for l in ctx.life:
        if l["team"] == T and l["kind"] in ("conveyor", "splitter", "harvester") and l["died"] is not None:
            if ctx.cause(l["died"], l["id"], T, l["x"], l["y"]) in ("spike", "turret", "builder") and (fl is None or l["died"] < fl):
                fl = l["died"]
    L = ledger.ledger(rep, T)
    return ht, fl, L["c150"]


def row(js, me, tag, log):
    j = json.load(open(js))
    w = j["winner"]
    res = "W" if w == me else ("L" if w else "D")
    s = "%-24s %s %4d %-18s" % (tag, res, j["turns"], j["win_condition"])
    err = js[:-5] + ".err"
    s += " tb/tmo=%d" % sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE|Traceback|V3ERR", ln, re.I))
    if log:
        e, mx, o10 = v3(err, me)
        s += " err=%d max_us=%d over10=%d" % (e, mx, o10)
    ht, fl, c = facts(js[:-5] + ".replay", me)
    s += " turret1=%s lineloss1=%s c150=%s/%s" % (ht, fl, c[0], c[1])
    return s


for js in sorted(glob.glob(os.path.join(S, "h2h", "*.json"))):
    m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, "v40:" + m + "_" + seat, False))
for js in sorted(glob.glob(os.path.join(S, "cut", "*.json"))):
    a, m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, a + ":" + m + "_" + seat, True))
