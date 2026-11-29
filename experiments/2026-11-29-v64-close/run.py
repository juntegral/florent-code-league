"""v64 local runner: JOBS lines `map seed A B` (folders under UP). --tle 10; replays to SCR. One JSON line per game:
winner, rounds, condition, Ti collected, first core damage round per side, core hp at end, exceptions / tle per side,
marks (stdout lines of the bot containing 'v64' / 'race' / 'PUPPET_FAIL' counts).
  python3 -I run.py UP SCR JOBFILE [PAR] [TAG]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
decode.STDOUT_CAP = 10**7
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
up, scr, jf = sys.argv[1:4]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 6
os.makedirs(scr, exist_ok=True)
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
env = dict(os.environ, PUPPET_REACT_FROM="0")


def one(j):
    m, seed, a, b = j
    tag = "%s_s%s_%s_%s" % (m, seed, a.replace("/", "-"), b.replace("/", "-"))
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"), "--seed",
                        seed, "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True, timeout=3000, env=env)
    out = {"map": m, "seed": seed, "A": a, "B": b}
    try:
        res = json.loads(p.stdout)
        out["winner"] = res.get("winner")
    except Exception:
        out["exit"] = p.returncode
        out["tail"] = (p.stdout + p.stderr)[-300:]
        return out
    out["tb"] = p.stderr.count("Traceback")
    try:
        d = decode.decode(rep)
    except Exception as e:
        out["dec"] = str(e)[:100]
        return out
    out["winner"] = d["result"].get("winner")
    out["cond"] = d["result"].get("win_condition")
    out["rounds"] = len(d["rounds"])
    last = d["rounds"][-1]
    for t in "AB":
        tl = t.lower()
        row = last.get(tl) or last.get(t) or {}
        out["ti_" + t] = row.get("titanium_collected")
        out["hp_" + t] = row.get("core_hp")
    first = {"A": None, "B": None}
    err = {"A": 0, "B": 0}
    tle = {"A": 0, "B": 0}
    marks = {"A": {}, "B": {}}
    for e in d["events"]:
        if e[1] == "damage" and e[4] == "core" and first[e[3]] is None:
            first[e[3]] = e[0]
        elif e[1] == "stdout_error":
            err[e[3]] += 1
        elif e[1] == "tle":
            tle[e[3]] += 1
        elif e[1] == "stdout":
            s = e[5]
            for k in ("v64", "PUPPET_FAIL", "PUPPET_RETRY"):
                if k in s:
                    marks[e[3]][k] = marks[e[3]].get(k, 0) + 1
                    if k == "v64" and marks[e[3]][k] <= 3:
                        marks[e[3]].setdefault("txt", []).append("r%d %s" % (e[0], s[:90]))
    out["dmg1"] = first
    out["err"] = err
    out["tle"] = tle
    out["marks"] = marks
    return out


with ThreadPoolExecutor(par) as ex:
    for o in ex.map(one, jobs):
        print(json.dumps(o), flush=True)
