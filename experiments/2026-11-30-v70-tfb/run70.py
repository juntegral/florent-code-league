#!/usr/bin/env python3
"""v66 copy (experiments/2026-11-30-v66-gotland-dovre/): the v63 runner with conn_ti read by int round (r100 / r200 / r400; the
v63 file read str keys and printed null), harvesters at r200, race-keep marks and rebuild counts. v63 adopt local checks (docs/build-v63-adopt-2026-11-29.md; the v62 runner with race-adopt marks). Runs JOBS (map seed A B; folder names under UP),
--tle 10, replays to SCR (scratch, not committed). Per game prints one JSON line: winner, Ti collected, connected Ti
harvesters (graphfeat flow, conn_ti) of each side at r50 / r100 / r200, V3 errors / over10 / Tracebacks / tled of the log
team, race marks (first turns, drops).
  python3 -I run_open.py UP SCR JOBFILE [PAR]"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-top7-study"))
import decode  # noqa: E402
from extract import analyze  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
up, scr, jf = sys.argv[1:4]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 6
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]


def one(j):
    m, seed, a, b = j
    tag = "%s_s%s_%s_%s" % (m, seed, a.replace("/", "-"), b.replace("/", "-"))
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"), "--seed", seed,
                        "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True, timeout=3000)
    try:
        res = json.loads(p.stdout)
    except Exception:
        res = {"exit": p.returncode, "out": p.stdout[-300:]}
    err = p.stderr
    v3 = {}
    for line in err.splitlines():
        if line.startswith("V3 "):
            d = json.loads(line[3:])
            v3.setdefault(d["team"], {})[d["id"]] = d
    errs = {t: sum(d["errors"] for d in u.values()) for t, u in v3.items()}
    o10 = {t: sum(d["over10"] for d in u.values()) for t, u in v3.items()}
    tb = sum(1 for x in err.splitlines() if "Traceback" in x)
    tle = {"A": 0, "B": 0}
    marks = {"A": [], "B": []}
    keep = {}
    h200 = {}
    conn = {}
    try:
        out = decode.decode(rep, with_entities=True)
        for e in out["events"]:
            if e[1] == "tle":
                tle[e[3]] += 1
            if e[1] in ("stdout", "stdout_error"):
                if "Traceback" in e[5]:
                    tb += 1
                for ln in e[5].splitlines():
                    if ln.startswith("race-keep") and " rebuild " in ln:
                        keep[e[3]] = keep.get(e[3], 0) + 1
                    elif ln.startswith(("race-drop", "race-end", "race-adopt", "race-keep")) or (ln.startswith("race ") and " core " in ln):
                        marks[e[3]].append("r%d:%s" % (e[0], ln[:70]))
        h200 = {t: out["rounds"][min(200, len(out["rounds"]) - 1)][t]["kinds"].get("harvester", 0) for t in "AB"}
        _, _, sides = analyze(rep)
        conn = {t: {r: (sides[t]["flow"].get(r) or {}).get("conn_ti") for r in (100, 200, 400)} for t in "AB"}
    except Exception as ex:
        conn = {"err": str(ex)[:80]}
    return {"tag": tag, "map": m, "seed": seed, "A": a, "B": b, "winner": res.get("winner"), "turns": res.get("turns"),
            "cond": res.get("win_condition"), "tiA": res.get("a_titanium_collected"), "tiB": res.get("b_titanium_collected"),
            "conn": conn, "h200": h200, "keep": keep, "errors": errs, "over10": o10, "tracebacks": tb, "tled": tle, "marks": marks, "exit": res.get("exit")}


with ThreadPoolExecutor(par) as ex:
    for r in ex.map(one, jobs):
        print(json.dumps(r))
        sys.stdout.flush()
