#!/usr/bin/env python3
"""v72 runner (copy of v71 run71.py) (run69.py's form): JOBS lines `map seed A B` (folder names under UP), fcode --tle 10, replays to SCR (scratch,
not committed). One JSON line per game: winner, turns, condition, Ti collected, V3 errors / over10 / Tracebacks / TLE, and
per seat Ti collected and harvesters at r200 / r400 / r700, harvesters removed (pulses + kills), heals, the first round
its core lost HP, and the DL marks named in MARKS (first round).
  python3 -I run71.py UP SCR JOBFILE [PAR]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
MARKS = ("push", "tl.plan", "strike.finish", "medic", "land.mines")
up, scr, jf = sys.argv[1:4]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 4
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
os.makedirs(scr, exist_ok=True)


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
        out["errtail"] = p.stderr[-300:]
        return out
    out.update(winner=res["winner"], turns=res["turns"], cond=res["win_condition"],
               tiA=res["a_titanium_collected"], tiB=res["b_titanium_collected"])
    err = p.stderr.splitlines()
    out["tb"] = sum(1 for x in err if "Traceback" in x)
    e = {"A": 0, "B": 0}
    o = {"A": 0, "B": 0}
    for x in err:
        if x.startswith("V3 "):
            try:
                d = json.loads(x[3:])
                e[d["team"]] += d["errors"]
                o[d["team"]] += d["over10"]
            except Exception:
                pass
    out["err"] = e
    out["over10"] = o
    try:
        d = decode.decode(rep)
    except Exception as ex:
        out["decode"] = str(ex)[:100]
        return out
    rd = d["rounds"]
    out["tle"] = sum(1 for ev in d["events"] if ev[1] == "tle")
    for t in "AB":
        th = "B" if t == "A" else "A"
        cp = []
        for k in (200, 400, 700):
            x = rd[min(k, len(rd)) - 1][t]
            cp.append([x["titanium_collected"], x["kinds"].get("harvester", 0)])
        out["cp" + t] = cp
        out["hrm" + t] = sum(1 for ev in d["events"] if ev[1] == "remove" and ev[3] == t and ev[4] == "harvester")
        out["heal" + t] = sum(1 for ev in d["events"] if ev[1] == "heal" and ev[3] == t)
        out["hit" + t] = next((ev[0] for ev in d["events"] if ev[1] == "damage" and ev[3] == t and ev[4] == "core"), None)
        cth = next(tuple(c["pos"]) for c in d["header"]["cores"] if c["team"] == th)
        sg = [ev[0] for ev in d["events"] if ev[1] == "place" and ev[3] == t and ev[4] == "spike" and
              max(abs(ev[5] - cth[0]), abs(ev[6] - cth[1])) <= 10]
        out["sg" + t] = [sum(1 for x in sg if x <= 200), len(sg)]   # t's spikes within 10 of the other core
        mk = {}
        for ev in d["events"]:
            if ev[1] == "stdout" and ev[3] == t:
                for line in ev[5].splitlines():
                    w = line.split()
                    if len(w) >= 3 and w[0] == "DL" and w[1] in MARKS:
                        mk.setdefault(w[1] + " " + w[2], ev[0])
                        mk["n " + w[1] + " " + w[2]] = mk.get("n " + w[1] + " " + w[2], 0) + 1
        out["m" + t] = mk
        # my barriers / spikes standing at r100 and r300 (the seal)
        for k in (100, 300):
            x = rd[min(k, len(rd)) - 1][t]["kinds"]
            out["bs%d%s" % (k, t)] = [x.get("barrier", 0), x.get("spike", 0), x.get("mine", 0)]
    return out


with ThreadPoolExecutor(par) as ex:
    for r in ex.map(one, jobs):
        print(json.dumps(r, sort_keys=True), flush=True)
