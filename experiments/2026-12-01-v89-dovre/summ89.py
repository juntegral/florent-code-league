"""v89 panel summary (panel.sh output in S): per arm against the base arm, paired by (cell / opponent, seat, seed):
  puppets (pn_ new seat-B, po_ gauntlet dovre A/B): wins, our mean Ti collected at r300 / r500 / end (replays), flips;
  rungames (rg_): RUSHT / CUTT / V75 mirror per seat: wins, mean Ti us/them, flips; errors (tracebacks, tle, puppet errors).
  python3 -I summ89.py S BASE ARM ... [--md]"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

S, BASE = sys.argv[1], sys.argv[2]
ARMS = [a for a in sys.argv[3:] if not a.startswith("--")]
_cache = {}


def col(rep, seat):
    if rep not in _cache:
        try:
            R = decode.decode(rep)["rounds"]
            _cache[rep] = {s: [R[min(r, len(R) - 1)][s]["titanium_collected"] for r in (300, 500)] for s in "AB"}
        except Exception:
            _cache[rep] = {s: [-1, -1] for s in "AB"}
    return _cache[rep][seat]


def pup(arm, kind):
    d, err = {}, 0
    p = os.path.join(S, "%s_%s" % (kind, arm), "res.jsonl")
    if not os.path.exists(p):
        return d, -1
    for ln in open(p):
        j = json.loads(ln)
        rep = os.path.join(S, "%s_%s" % (kind, arm), "rep", "%s_%s_s%s.replay26" % (j["cell"], arm, j["seed"]))
        c = col(rep, j["us"])
        d[(j["cell"], j["seed"])] = (j["winner"] == "us", j["ti_us"], j["ti_them"], c[0], c[1], j["turns"])
        err += j.get("pup_err", 0) + j.get("our_tb", 0) + j.get("our_tle", 0)
    return d, err


def rg(arm):
    d, err = {}, 0
    p = os.path.join(S, "rg_%s.jsonl" % arm)
    if not os.path.exists(p):
        return d, -1
    for ln in open(p):
        j = json.loads(ln)
        e = j["tracebacks"] + sum(j["tled"].values()) + len(j["errors"])
        err += e
        for seat in "AB":
            o = "B" if seat == "A" else "A"
            if j[seat] != arm:
                continue
            opp = j[o] if j[o] != arm else "v75"
            if j["A"] == j["B"] and seat == "A":
                pass
            d[(opp, seat, j["seed"])] = (j["winner"] == seat, j["ti" + seat], j["ti" + o], j["turns"])
    return d, err


def flips(b, a):
    lw = sum(1 for k in a if k in b and a[k][0] and not b[k][0])
    wl = sum(1 for k in a if k in b and not a[k][0] and b[k][0])
    return lw, wl


def show_pup(kind, title):
    print("\n## %s" % title)
    data = {x: pup(x, kind) for x in [BASE] + ARMS}
    cells = sorted({k[0] for d, _ in data.values() for k in d})
    print("| cell | " + " | ".join("%s W, Ti r300/r500/end" % x for x in data) + " |")
    print("|---|" + "---|" * len(data))
    for c in cells:
        row = []
        for x, (d, _) in data.items():
            g = [v for k, v in d.items() if k[0] == c]
            n = max(1, len(g))
            row.append("%d/%d, %d/%d/%d" % (sum(v[0] for v in g), len(g), sum(v[3] for v in g) / n, sum(v[4] for v in g) / n,
                                             sum(v[1] for v in g) / n) if g else "-")
        print("| %s | %s |" % (c, " | ".join(row)))
    tot = []
    for x, (d, e) in data.items():
        lw, wl = flips(data[BASE][0], d)
        tot.append("%s %d/%d (L->W %d, W->L %d) err %d" % (x, sum(v[0] for v in d.values()), len(d), lw, wl, e))
    print("| total | " + " | ".join(tot) + " |")


show_pup("pn", "new seat-B puppets (v89)")
show_pup("po", "gauntlet dovre puppets")
print("\n## RUSHT / CUTT / V75 mirror (arm in seat)")
data = {x: rg(x) for x in [BASE] + ARMS}
keys = sorted({k[:2] for d, _ in data.values() for k in d})
print("| opp seat | " + " | ".join(data) + " |")
print("|---|" + "---|" * len(data))
for k in keys:
    row = []
    for x, (d, _) in data.items():
        g = [v for kk, v in d.items() if kk[:2] == k]
        n = max(1, len(g))
        row.append("%d/%d %d/%d" % (sum(v[0] for v in g), len(g), sum(v[1] for v in g) / n, sum(v[2] for v in g) / n) if g else "-")
    print("| %s %s | %s |" % (k[0], k[1], " | ".join(row)))
tot = []
for x, (d, e) in data.items():
    lw, wl = flips(data[BASE][0], d)
    tot.append("%s %d/%d (L->W %d, W->L %d) err %d" % (x, sum(v[0] for v in d.values()), len(d), lw, wl, e))
print("| total | " + " | ".join(tot) + " |")
