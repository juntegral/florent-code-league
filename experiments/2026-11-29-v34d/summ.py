"""v34d safety summary (scratch S from run_seq.sh / all.sh): per game W/L, turns, win condition, and from the stderr of the
LOG copies the V3 report numbers (errors, max unit-turn us, turns over 10 ms) and the rush answer's lines
(`rush sentinel|spike|attack`); from the upload copies' replays the `DL defense.rush` stdout lines (tools/replay/decode.py).
  python3 -I experiments/2026-11-29-v34d/summ.py S"""
import glob
import json
import os
import re
import subprocess
import sys

S = sys.argv[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def v3(err, team):
    """(errors, max unit-turn us, turns over 10 ms) of team's units: the last V3 report line of each unit id."""
    last = {}
    for ln in open(err):
        if ln.startswith("V3 {"):
            d = json.loads(ln[3:])
            if d["team"] == team:
                last[d["id"]] = d
    return (sum(d["errors"] for d in last.values()), max([d["max_us"] for d in last.values()] or [0]),
            sum(d["over10"] for d in last.values()))


def dlrush(rep, team):
    out = os.path.join(S, "dec", os.path.basename(rep) + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", out],
                       capture_output=True)
    d = json.load(open(out))
    c = {}
    for ev in d["events"]:
        if ev[1] == "stdout" and ev[3] == team and "DL defense.rush" in ev[5]:
            k = ev[5].split()[2]
            c[k] = c.get(k, 0) + 1
    esent = sum(1 for ev in d["events"] if ev[1] == "place" and ev[3] != team and ev[4] in ("sentinel", "gunner"))
    return c, esent


def row(js, me_seat, tag, err=None):
    j = json.load(open(js))
    w = j["winner"]
    res = "W" if w == me_seat else ("L" if w else "D")
    s = "%-28s %s %4d %-18s" % (tag, res, j["turns"], j["win_condition"])
    if err:
        e, mx, o10 = v3(err, me_seat)
        tmo = sum(1 for ln in open(err) if re.search(r"time ?out|exceed|TLE", ln, re.I))
        s += " err=%d max_us=%d over10=%d tmo_lines=%d" % (e, mx, o10, tmo)
        c = {}
        for ln in open(err):
            for m in re.findall(r"rush (sentinel|spike|attack)", ln):
                if (" id=" in ln):
                    c[m] = c.get(m, 0) + 1
        s += " rush=%s" % c
    else:
        c, es = dlrush(js.replace("/err/", "/rep/").replace(".json", ".replay") if "/err/" in js else js.replace(".json", ".replay"), me_seat)
        s += " DLrush=%s enemy_turrets_placed=%d" % (c, es)
    return s


for js in sorted(glob.glob(os.path.join(S, "err", "*.json"))):
    n = os.path.basename(js)[:-5]
    a, m, seat, sd = n.split("_")
    log = a.endswith("log")
    print(row(js, seat, n, js[:-5] + ".err" if log else None))
for js in sorted(glob.glob(os.path.join(S, "rush", "*.json"))):
    n = os.path.basename(js)[:-5]
    print(row(js, "A", "rusht:" + n))
