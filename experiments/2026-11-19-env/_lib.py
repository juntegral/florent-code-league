"""Shared helpers for the 2026-11-19 environment measurements.

Runs `fcode run` as a subprocess (one match per process), records the command line,
the result JSON and the wall-clock time. Replays go to a scratch folder and are deleted.
Usage: imported by the m*.py scripts in this folder; run them from the repo root.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
# replays are written here and deleted after each match; set FLORENT_SCRATCH to choose the folder
SCRATCH = os.environ.get("FLORENT_SCRATCH") or os.path.join(tempfile.gettempdir(), "florent-scratch")
MAPS = ["dev_open12", "dev_walls16", "dev_big20"]


def cmd_for(a, b, mp, seed, tle, replay="<scratch>/r.replay26"):
    return [FCODE, "run", a, b, f"maps/dev/{mp}.map26", "--seed", str(seed),
            "--tle", str(tle), "--mark", "0", "--json", "--replay", replay]


def run_one(a, b, mp, seed, tle=10, env=None, tag=None):
    """Run one match. Returns dict with cmd, wall seconds, exit code and the result fields."""
    os.makedirs(SCRATCH, exist_ok=True)
    fd, replay = tempfile.mkstemp(suffix=".replay26", dir=SCRATCH)
    os.close(fd)
    cmd = cmd_for(a, b, mp, seed, tle, replay)
    e = dict(os.environ)
    if env:
        e.update(env)
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, env=e, capture_output=True, text=True)
    wall = time.perf_counter() - t0
    try:
        os.remove(replay)
    except OSError:
        pass
    rec = {"a": a, "b": b, "map": mp, "seed": seed, "tle": tle, "wall_s": round(wall, 3),
           "exit": p.returncode}
    if tag is not None:
        rec["tag"] = tag
    shown = " ".join(cmd_for(a, b, mp, seed, tle)).replace(ROOT + "/", "")
    rec["cmd"] = shown
    out = p.stdout.strip().splitlines()
    try:
        rec["result"] = json.loads(out[-1]) if out else None
        if isinstance(rec["result"], dict):
            rec["result"].pop("replay", None)  # scratch path, not part of the outcome
    except ValueError:
        rec["result"] = None
        rec["stdout"] = p.stdout[-500:]
    if p.returncode != 0 or rec["result"] is None or "error" in (rec["result"] or {}):
        rec["stderr"] = p.stderr[-500:]
    probe = parse_probe(p.stderr)
    if probe:
        rec["probe"] = probe
    lab = [ln[4:] for ln in p.stderr.splitlines() if ln.startswith("LAB ")]
    if lab:
        rec["lab"] = lab
    tb = p.stderr.count("Traceback (most recent call last)")
    if tb:
        rec["tracebacks"] = tb
    return rec


def parse_probe(stderr):
    """Fold the bots/_probe PROBE lines (cumulative per unit) into per-(team, type) totals."""
    last = {}
    for ln in stderr.splitlines():
        if ln.startswith("PROBE "):
            d = json.loads(ln[6:])
            last[(d["team"], d["id"])] = d
    out = {}
    for d in last.values():
        k = d["team"] + ":" + d["type"]
        o = out.setdefault(k, {"units": 0, "n": 0, "sum_us": 0, "max_us": 0, "over5": 0,
                               "over8": 0, "over10": 0, "interrupted": 0})
        o["units"] += 1
        for f in ("n", "sum_us", "over5", "over8", "over10", "interrupted"):
            o[f] += d[f]
        o["max_us"] = max(o["max_us"], d["max_us"])
    return out


def run_many(jobs, procs=4, echo=True):
    """jobs: list of kwargs dicts for run_one. Returns records in job order."""
    with ThreadPoolExecutor(max_workers=procs) as ex:
        recs = list(ex.map(lambda kw: run_one(**kw), jobs))
    if echo:
        for r in recs:
            show(r)
    return recs


def show(r):
    print("$ " + r["cmd"] + (f"   # {r['tag']}" if r.get("tag") else ""))
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
    if r["exit"] != 0 or r["result"] is None or "error" in (r["result"] or {}):
        print(f"EXIT {r['exit']} {r.get('stderr', '')!r}")
    sys.stdout.flush()


def key(res):
    """The part of a result used to call two runs 'the same'."""
    return json.dumps(res, sort_keys=True)
