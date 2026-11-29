"""v35b safety summary (scratch S from all.sh): per game W/L, turns, win condition, our Ti stock at r100/200/300, r150
connected Ti harvesters us/them, raid-spike Ti and count (ledger.py, r<300); for the LOG copies the V3 report numbers
(errors, max unit-turn us, turns over 10 ms) and time-out lines in stderr.
  python3 -I experiments/2026-11-29-v35b/summ.py S"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger  # noqa: E402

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


def row(js, me, tag, log):
    j = json.load(open(js))
    w = j["winner"]
    res = "W" if w == me else ("L" if w else "D")
    s = "%-28s %s %4d %-18s" % (tag, res, j["turns"], j["win_condition"])
    err = js[:-5] + ".err"
    tmo = sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE|Traceback", ln, re.I))
    s += " tmo/tb_lines=%d" % tmo
    if log:
        e, mx, o10 = v3(err, me)
        s += " err=%d max_us=%d over10=%d" % (e, mx, o10)
    else:
        L = ledger.ledger(js[:-5].replace("/err/", "/rep/") + ".replay", me)
        ti = L["ti"]
        s += " ti100/200/300=%s c150=%s/%s raid=%d/%d" % ("/".join(str(ti[r][0]) if r in ti else "-" for r in (100, 200, 300)),
                                                         L["c150"][0], L["c150"][1], L["spend"].get("spike.raid", 0),
                                                         L["n"].get("spike.raid", 0))
    return s


for js in sorted(glob.glob(os.path.join(S, "err", "*.json"))):
    n = os.path.basename(js)[:-5]
    a, m, seat, sd = n.split("_")
    print(row(js, seat, n, a.endswith("log")))
for js in sorted(glob.glob(os.path.join(S, "rush", "*.json"))):
    n = os.path.basename(js)[:-5]
    a, m, seat = n.split("_")
    print(row(js, seat, "rusht:" + n, False))
