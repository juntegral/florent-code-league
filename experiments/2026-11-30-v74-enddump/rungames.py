#!/usr/bin/env python3
"""v74 copy (+ end-dump marks, PAR env) of the v63 copy of experiments/2026-11-29-v61-race/rungames.py (+ end stock stA / stB). Runs JOBS (map seed A B; A/B = folder names under UP), three
at a time, --tle 10, replays to SCR; prints per game: winner, Ti collected each side, V3 errors / over10 of the log team,
Tracebacks, tled turns of the replay, race marks of the race team (first-turn marks, drops).
  python3 -I rungames.py UP SCR JOBFILE
JOBFILE lines: <map> <seed> <A> <B>  (e.g. varanger 1 new/v60log base/v60)."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
up, scr, jf = sys.argv[1:4]
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]


def one(j):
    m, seed, a, b = j
    tag = "%s_s%s_%s_%s" % (m, seed, a.replace("/", "-"), b.replace("/", "-"))
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"), "--seed", seed,
                        "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True, timeout=1800)
    try:
        res = json.loads(p.stdout)
    except Exception:
        res = {"exit": p.returncode, "out": p.stdout[-300:]}
    return j, tag, res, p.stderr, rep


def summary(j, tag, res, err, rep):
    v3 = {}
    for line in err.splitlines():
        if line.startswith("V3 "):
            d = json.loads(line[3:])
            v3.setdefault(d["team"], {})[d["id"]] = d
    errs = {t: sum(d["errors"] for d in u.values()) for t, u in v3.items()}
    o10 = {t: sum(d["over10"] for d in u.values()) for t, u in v3.items()}
    mx = {t: max(d["max_us"] for d in u.values()) for t, u in v3.items()}
    tb = sum(1 for x in err.splitlines() if "Traceback" in x)
    tle = {"A": 0, "B": 0}
    marks = {"A": [], "B": []}
    harv = {}
    try:
        out = decode.decode(rep, with_entities=True)
        harv = {t: out["rounds"][-1][t]["kinds"].get("harvester") for t in "AB"}
        for e in out["events"]:
            if e[1] == "tle":
                tle[e[3]] += 1
            if e[1] in ("stdout", "stdout_error"):
                if "Traceback" in e[5]:
                    tb += 1
                for ln in e[5].splitlines():
                    if ln.startswith(("race-drop", "race-end", "end-dump")) or (ln.startswith("race ") and " core " in ln) or "+race" in ln:
                        marks[e[3]].append("r%d:%s" % (e[0], ln[:60]))
    except Exception as ex:
        tle["decode"] = str(ex)[:60]
    return {"tag": tag, "map": j[0], "seed": j[1], "A": j[2], "B": j[3], "winner": res.get("winner"), "turns": res.get("turns"),
            "cond": res.get("win_condition"), "tiA": res.get("a_titanium_collected"), "tiB": res.get("b_titanium_collected"), "stA": res.get("a_titanium"), "stB": res.get("b_titanium"),
            "errors": errs, "over10": o10, "max_us": mx, "tracebacks": tb, "tled": tle, "marks": marks, "harv": harv, "exit": res.get("exit")}


with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
    for r in ex.map(lambda j: summary(*one(j)), jobs):
        print(json.dumps(r))
        sys.stdout.flush()
