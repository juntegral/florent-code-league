"""v67 local runner: JOBS lines `map seed A B` (folders under UP). --tle 10; replays to SCR. One JSON line per game:
winner, rounds, condition, end Ti collected, per side: Ti collected at r100 / r200, harvesters standing at r150,
conveyors lost by r200, first core damage round, builders killed by the other side's mines, exceptions (stdout errors +
tracebacks), TLE turns, slow turns (>= 5 ms) and the marks (stdout lines with 'thx ' / 'land.mines').
  python3 -I run.py UP SCR JOBFILE [PAR]"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode  # noqa: E402

decode.STDOUT_CAP = 10 ** 7
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
up, scr, jf = sys.argv[1:4]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 6
os.makedirs(scr, exist_ok=True)
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]


def one(j):
    m, seed, a, b = j
    tag = "%s_s%s_%s_%s" % (m, seed, a.replace("/", "-"), b.replace("/", "-"))
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"), "--seed",
                        seed, "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True, timeout=3000)
    out = {"map": m, "seed": seed, "A": a, "B": b, "exit": p.returncode}
    try:
        json.loads(p.stdout)
    except Exception:
        out["tail"] = (p.stdout + p.stderr)[-300:]
        return out
    out["tb"] = p.stderr.count("Traceback")
    try:
        d = decode.decode(rep, with_entities=True)
    except Exception as e:
        out["dec"] = str(e)[:100]
        return out
    R = d["rounds"]
    out["winner"] = d["result"].get("winner")
    out["cond"] = d["result"].get("win_condition")
    out["rounds"] = len(R)
    life = {l["id"]: l for l in d["lifetimes"]}
    for t in "AB":
        out["ti_" + t] = R[-1][t]["titanium_collected"]
        out["t100_" + t] = R[min(100, len(R) - 1)][t]["titanium_collected"]
        out["t200_" + t] = R[min(200, len(R) - 1)][t]["titanium_collected"]
        out["h150_" + t] = R[min(150, len(R) - 1)][t]["kinds"].get("harvester", 0)
    first = {"A": None, "B": None}
    err = {"A": 0, "B": 0}
    tle = {"A": 0, "B": 0}
    conv = {"A": 0, "B": 0}
    mk = {"A": 0, "B": 0}      # enemy builders my mines killed
    marks = {"A": {}, "B": {}}
    for e in d["events"]:
        if e[1] == "damage" and e[4] == "core" and first[e[3]] is None:
            first[e[3]] = e[0]
        elif e[1] == "remove" and e[4] == "conveyor" and e[0] <= 200:
            conv[e[3]] += 1
        elif e[1] == "mine":
            v = life.get(e[3], {}).get("team")
            if v in ("A", "B"):
                mk["B" if v == "A" else "A"] += 1
        elif e[1] == "stdout_error":
            err[e[3]] += 1
        elif e[1] == "tle":
            tle[e[3]] += 1
        elif e[1] == "stdout":
            s = e[5]
            for k in ("thx throw", "thx spike", "thx err", "land.mines mine", "land.mines seen", "land.mines rest",
                      "throw.raid throw", "throw.raid spike", "bad="):
                if k in s:
                    marks[e[3]][k] = marks[e[3]].get(k, 0) + 1
    out["dmg1"] = first
    out["conv_lost200"] = conv
    out["mine_kills"] = mk
    out["err"] = err
    out["tle"] = tle
    out["slow"] = d["result"]["slow_turns_5ms"]
    out["maxus"] = d["result"]["max_exec_us"]
    out["marks"] = marks
    return out


with ThreadPoolExecutor(par) as ex:
    for o in ex.map(one, jobs):
        print(json.dumps(o), flush=True)
