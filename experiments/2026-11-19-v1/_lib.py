"""Helpers for the 2026-11-19 v1 experiments: one `fcode run` per process, replays in the scratch folder.
Run the scripts from the repo root. FLORENT_SCRATCH chooses the folder for replays."""
import json
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
SCRATCH = os.environ.get("FLORENT_SCRATCH") or os.path.join(tempfile.gettempdir(), "florent-scratch")
SPLIT = json.load(open(os.path.join(ROOT, "experiments", "2026-11-19-env", "map_split.json")))


def cmd_for(a, b, mp, seed, replay):
    return [FCODE, "run", a, b, f"maps/{mp}.map26", "--seed", str(seed), "--tle", "10", "--mark", "0", "--json", "--replay", replay]


def parse_v1(stderr):
    """Fold the V1 summary lines (cumulative per unit) into per-(team, type) totals."""
    last = {}
    for ln in stderr.splitlines():
        if ln.startswith("V1 "):
            d = json.loads(ln[3:])
            last[(d["team"], d["id"])] = d
    out = {}
    for d in last.values():
        k = d["team"] + ":" + d["type"]
        o = out.setdefault(k, {"units": 0, "n": 0, "sum_us": 0, "max_us": 0, "over5": 0, "over8": 0, "over10": 0, "interrupted": 0, "errors": 0})
        o["units"] += 1
        for f in ("n", "sum_us", "over5", "over8", "over10", "interrupted", "errors"):
            o[f] += d[f]
        o["max_us"] = max(o["max_us"], d["max_us"])
    return out


def run_one(a, b, mp, seed, env=None, keep_replay=None):
    os.makedirs(SCRATCH, exist_ok=True)
    if keep_replay:
        replay = keep_replay
    else:
        fd, replay = tempfile.mkstemp(suffix=".replay26", dir=SCRATCH)
        os.close(fd)
    cmd = cmd_for(a, b, mp, seed, replay)
    e = dict(os.environ)
    if env:
        e.update(env)
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, env=e, capture_output=True, text=True)
    wall = time.perf_counter() - t0
    if not keep_replay:
        try:
            os.remove(replay)
        except OSError:
            pass
    rec = {"a": a, "b": b, "map": mp, "seed": seed, "wall_s": round(wall, 2), "exit": p.returncode,
           "cmd": " ".join(cmd_for(a, b, mp, seed, "<scratch>/r.replay26")).replace(ROOT + "/", "")}
    out = p.stdout.strip().splitlines()
    try:
        rec["result"] = json.loads(out[-1]) if out else None
        if isinstance(rec["result"], dict):
            rec["result"].pop("replay", None)
    except ValueError:
        rec["result"] = None
        rec["stdout"] = p.stdout[-400:]
    if p.returncode != 0 or rec["result"] is None or "error" in (rec["result"] or {}):
        rec["stderr"] = p.stderr[-600:]
    v1 = parse_v1(p.stderr)
    if v1:
        rec["v1"] = v1
    rec["tracebacks"] = p.stderr.count("Traceback (most recent call last)")
    rec["v1err_lines"] = [ln for ln in p.stderr.splitlines() if ln.startswith("V1ERR")][:5]
    return rec


def run_many(jobs, procs=4):
    with ThreadPoolExecutor(max_workers=procs) as ex:
        return list(ex.map(lambda kw: run_one(**kw), jobs))


def show(r):
    print("$ " + r["cmd"])
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
    if r["exit"] != 0 or r["result"] is None or "error" in (r["result"] or {}):
        print(f"EXIT {r['exit']} {r.get('stderr', '')!r}")
