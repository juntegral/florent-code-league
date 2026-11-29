"""v41 safety summary (scratch S from all.sh): per game W/L, turns, win condition, Traceback/time-out lines in stderr;
from the replay: the round my core died (core_destroyed losses), rush waves = births of enemy sentinels/gunners within
r2 64 of my core corner (defense.rush_r2), grouped into waves split by a 40-round gap; for the first two waves the
start round and my Ti stock that round (w1, w2: round:Ti); my counter-sentinels within r2 64 of my core (count);
r150 connected Ti harvesters us/them (experiments/2026-11-29-v35b/ledger.py, the lever).
  python3 -I experiments/2026-11-29-v41/summ.py S"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v35b"))
import ledger  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
S = sys.argv[1]


def facts(rep, T):
    D = decode.decode(rep, True)
    E = "B" if T == "A" else "A"
    ti = {x["r"]: x[T]["titanium"] for x in D["rounds"]}
    core = [(l["x"], l["y"]) for l in D["lifetimes"] if l["kind"] == "core" and l["team"] == T][0]
    d2 = lambda l: (l["x"] - core[0]) ** 2 + (l["y"] - core[1]) ** 2
    en = sorted(l["born"] for l in D["lifetimes"] if l["team"] == E and l["kind"] in ("sentinel", "gunner") and d2(l) <= 64)
    waves = []
    for b in en:
        if not waves or b - waves[-1][-1] > 40:
            waves.append([b])
        else:
            waves[-1].append(b)
    ws = ["%d:%d(n%d)" % (w[0], ti.get(w[0], -1), len(w)) for w in waves[:3]]
    mine = sum(1 for l in D["lifetimes"] if l["team"] == T and l["kind"] == "sentinel" and d2(l) <= 64)
    L = ledger.ledger(rep, T)
    return ws, mine, L["c150"]


def row(js, me, tag):
    j = json.load(open(js))
    w = j["winner"]
    res = "W" if w == me else ("L" if w else "D")
    s = "%-22s %s %4d %-19s" % (tag, res, j["turns"], j["win_condition"])
    err = js[:-5] + ".err"
    s += " tb/tmo=%d" % sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE|Traceback|Error", ln, re.I))
    ws, mine, c = facts(js[:-5] + ".replay", me)
    dead = j["turns"] if (res == "L" and j["win_condition"] == "core_destroyed") else "-"
    s += " coredead=%s waves=%s mysen=%d c150=%s/%s" % (dead, ",".join(ws) or "-", mine, c[0], c[1])
    return s


for js in sorted(glob.glob(os.path.join(S, "h2h", "*.json"))):
    m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, "v41:" + m + "_" + seat))
    print(row(js, "B" if seat == "A" else "A", "  v39:" + m + "_" + seat))
for js in sorted(glob.glob(os.path.join(S, "rush", "*.json"))):
    a, m, seat = os.path.basename(js)[:-5].split("_")
    print(row(js, seat, a + ":" + m + "_" + seat))
