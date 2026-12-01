#!/usr/bin/env python3
"""v69 runner: JOBS lines `map seed A B` (folder names under UP), fcode --tle 10, replays to SCR (scratch, not committed).
One JSON line per game: winner, turns, condition, Ti collected, V3 errors / over10 / Tracebacks / TLE lines, and per seat
from the replay stdout the tl.plan / strike.finish marks (first round of each), our sentinels built within Chebyshev 4 of
the enemy core, the first round the enemy core lost HP.
  python3 -I run69.py UP SCR JOBFILE [PAR]"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
up, scr, jf = sys.argv[1:4]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 4
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
os.makedirs(scr, exist_ok=True)


def cheb(x, y, c):
    return max(max(c[0] - x, 0, x - c[0] - 1), max(c[1] - y, 0, y - c[1] - 1))


def one(j):
    m, seed, a, b = j
    tag = "%s_s%s_%s_%s" % (m, seed, a.replace("/", "-"), b.replace("/", "-"))
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"),
                        "--seed", seed, "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True,
                       timeout=3000)
    out = {"map": m, "seed": seed, "A": a, "B": b, "exit": p.returncode}
    try:
        res = json.loads(p.stdout)
    except Exception:
        out["out"] = p.stdout[-300:]
        return out
    out.update(winner=res["winner"], turns=res["turns"], cond=res["win_condition"],
               tiA=res["a_titanium_collected"], tiB=res["b_titanium_collected"])
    err = p.stderr.splitlines()
    out["tb"] = sum(1 for x in err if "Traceback" in x)
    e = {"A": 0, "B": 0}
    o = {"A": 0, "B": 0}
    for x in err:
        if x.startswith("V3 "):
            d = json.loads(x[3:])
            e[d["team"]] += d["errors"]
            o[d["team"]] += d["over10"]
    out["err"] = e
    out["over10"] = o
    try:
        d = decode.decode(rep)
    except Exception as ex:
        out["decode"] = str(ex)[:100]
        return out
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    out["tle"] = sum(1 for ev in d["events"] if ev[1] == "tle")
    out["tleT"] = {t: sum(1 for ev in d["events"] if ev[1] == "tle" and ev[3] == t) for t in "AB"}
    for t in "AB":
        th = "B" if t == "A" else "A"
        mk = {}
        for ev in d["events"]:
            if ev[1] == "stdout" and ev[3] == t:
                for line in ev[5].splitlines():
                    w = line.split()
                    if len(w) >= 3 and w[0] == "DL" and w[1] in ("tl.plan", "strike.finish"):
                        k = w[1] + " " + w[2] + ("" if w[2] not in ("gate", "light") else " " + w[-1])
                        mk.setdefault(k, ev[0])
        sen = sum(1 for ev in d["events"] if ev[1] == "place" and ev[3] == t and ev[4] == "sentinel" and
                  cheb(ev[5], ev[6], cores[th]) <= 4 and cheb(ev[5], ev[6], cores[th]) < cheb(ev[5], ev[6], cores[t]))
        hit = next((ev[0] for ev in d["events"] if ev[1] == "damage" and ev[3] == th and ev[4] == "core"), None)
        out["m" + t] = mk
        out["fin" + t] = sen
        out["hit" + t] = hit
    return out


with ThreadPoolExecutor(par) as ex:
    for r in ex.map(one, jobs):
        print(json.dumps(r, sort_keys=True), flush=True)
