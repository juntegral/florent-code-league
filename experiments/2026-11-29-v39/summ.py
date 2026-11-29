"""v39 safety summary (scratch S from all.sh): per game W/L, turns, win condition, Traceback/time-out lines in stderr;
from the replay: first Voltium delivery round (first round voltium_collected > 0), first armed home turret round (first
round a gunner/sentinel of mine within Chebyshev 8 of my core stands while my ammo >= 4), the round my core died (only
on a core_destroyed loss), r150 connected Ti harvesters us/them (experiments/2026-11-29-v35b/ledger.py); for the LOG
copies the V3 report numbers (errors, max unit-turn us, over 10 ms) and the volt.retry count.
  python3 -I experiments/2026-11-29-v39/summ.py S"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v35b"))
import ledger  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-cut-count"))
import cutlib as CL  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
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
    D = decode.decode(rep, True)
    rd = D["rounds"]
    core = [(l["x"], l["y"]) for l in D["lifetimes"] if l["kind"] == "core" and l["team"] == T][0]
    cd = lambda l: max(max(core[0] - l["x"], 0, l["x"] - core[0] - 1), max(core[1] - l["y"], 0, l["y"] - core[1] - 1))
    tur = [l for l in D["lifetimes"] if l["team"] == T and l["kind"] in ("gunner", "sentinel") and cd(l) <= 8]
    v1 = next((x["r"] for x in rd if x[T]["voltium_collected"] > 0), None)
    arm = None
    for x in rd:
        if x[T]["ammo"] >= 4 and any(l["born"] <= x["r"] and (l["died"] is None or l["died"] > x["r"]) for l in tur):
            arm = x["r"]
            break
    L = ledger.ledger(rep, T)
    return v1, arm, L["c150"], L["ti"].get(300, ("-", "-"))[1]


def row(js, me, tag, log):
    j = json.load(open(js))
    w = j["winner"]
    res = "W" if w == me else ("L" if w else "D")
    s = "%-22s %s %4d %-19s" % (tag, res, j["turns"], j["win_condition"])
    err = js[:-5] + ".err"
    s += " tb/tmo=%d" % sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE|Traceback", ln, re.I))
    if log:
        e, mx, o10 = v3(err, me)
        s += " err=%d max_us=%d over10=%d retry=%d" % (e, mx, o10, sum(1 for ln in open(err) if "volt retry" in ln))
    v1, arm, c, t300 = facts(js[:-5] + ".replay", me)
    dead = j["turns"] if (res == "L" and j["win_condition"] == "core_destroyed") else "-"
    s += " volt1=%s armed1=%s coredead=%s c150=%s/%s tic300=%s" % (v1, arm, dead, c[0], c[1], t300)
    return s


for js in sorted(glob.glob(os.path.join(S, "h2h", "*.json"))):
    m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, "v39:" + m + "_" + seat, False))
    print(row(js, "B" if seat == "A" else "A", "  v38:" + m + "_" + seat, False))
for js in sorted(glob.glob(os.path.join(S, "rush", "*.json"))):
    a, m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, a + ":" + m + "_" + seat, True))
for js in sorted(glob.glob(os.path.join(S, "abl", "*.json"))):
    a, m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, "abl " + a + ":" + m + "_" + seat, True))
