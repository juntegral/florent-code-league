#!/usr/bin/env python3
"""Parallel batch runner with warm workers and a result cache.

  python3 -I tools/fastrun/batch.py --us DIR --opp DIR --maps m1,m2|--map-glob 'dev/*' --seeds 1-4 [--seats A,B]
        [--par 4] [--tle 10] [--out RES.jsonl] [--no-cache] [--backend fast|cli] [--keep-replays DIR] [--quiet]

Output: one JSON line per game (tools/gate.py fields: us, opp, map, seat, seed, us_w, winner, cond, turns, us_ti,
op_ti, us_st, tle_us, tle_op, tb) + key, state hash (`hash`), wall_s, cpu_s, cached, backend, result (the engine's own
result dict). Order = finish order; a game already in --out is skipped (resume).

Backends: `fast` = N warm worker processes (tools/fastrun/worker.py), each plays many games with the engine imported
once; `cli` = one `fcode run ... --json --replay` subprocess per game (what tools/gate.py does), for comparison.
Cache (default ~/.cache/florent-fastrun/results.jsonl, FASTRUN_CACHE to move it): rows by key (engine id, tle, both
bots' code hashes, map hash, seed). A cached game is not played again. `--no-cache` plays everything (and still adds).
"""
import argparse
import glob
import json
import os
import queue
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
from statehash import summarize  # noqa: E402

ENV = dict(os.environ, FCODE_NO_UPDATE_CHECK="1")
# The engine's subinterpreters copy the worker's startup sys.path. `fcode run` starts as .venv/bin/fcode, so its
# sys.path[0] is .venv/bin; the worker gets the same entry at the same place from PYTHONPATH (with -P, its own folder
# is not added). Checked with a probe bot printing sys.path from inside a game (README "sys.path").
WORKER_ENV = dict(ENV, PYTHONPATH=os.path.join(common.ROOT, ".venv", "bin"))
WORKER_ENV.pop("PYTHONHOME", None)


class Worker:
    def __init__(self, cpu=None):
        self.p = None
        self.env = dict(WORKER_ENV)
        if cpu is not None:
            self.env["FASTRUN_CPU"] = str(cpu)
        self.start()

    def start(self):
        self.p = subprocess.Popen([common.VENV_PY, "-P", os.path.join(HERE, "worker.py")], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1,
                                  cwd=common.ROOT, env=self.env)

    def play(self, job):
        try:
            self.p.stdin.write(json.dumps(job) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
        except (BrokenPipeError, OSError):
            line = ""
        if not line:                         # worker died (engine abort): restart, report the game as failed
            rc = self.p.poll()
            self.start()
            return {"res": None, "err": "worker died rc=%s" % rc}
        return json.loads(line)

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=30)
        except Exception:
            self.p.kill()


def play_fast(worker, job, keep_dir=None, turn_hashes=False):
    j = dict(job)
    if keep_dir:
        j["keep_replay"] = os.path.join(keep_dir, "%s.replay26" % job["key"][:16])
    j["turn_hashes"] = turn_hashes
    out = worker.play(j)
    s = out.get("summary") or {}
    extra = {"backend": "fast", "wall_s": out.get("wall_s"), "cpu_s": out.get("cpu_s"), "tle": s.get("tle"),
             "tb": s.get("tb", 0), "hash": (s.get("final") or "")[:16] or None}
    if turn_hashes:
        extra["turn_hashes"] = s.get("turn_hashes")
    if out.get("err"):
        extra["err"] = out["err"]
    return common.row(job, out.get("res"), extra)


def play_cli(job, keep_dir=None, turn_hashes=False):
    """The official path, exactly as tools/gate.py:58: fcode run A B MAP --seed N --tle T --json --replay R."""
    d = keep_dir or common.SCRATCH
    os.makedirs(d, exist_ok=True)
    rp = os.path.join(d, "cli-%s-%d.replay26" % (job["key"][:16], os.getpid() * 1000 + threading.get_ident() % 1000))
    cmd = [common.FCODE, "run", job["a"], job["b"], job["map_path"], "--seed", str(job["seed"]), "--tle",
           str(job["tle"]), "--json", "--replay", rp]
    t0 = time.perf_counter()
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=common.ROOT, env=ENV)
    wall = time.perf_counter() - t0
    extra = {"backend": "cli", "wall_s": round(wall, 3), "cpu_s": None}
    try:
        res = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        extra["err"] = (p.stdout + p.stderr)[-300:]
        return common.row(job, None, extra)
    if "error" in res:
        extra["err"] = res["error"]
        return common.row(job, None, extra)
    with open(rp, "rb") as fh:
        s = summarize(fh.read())
    if not keep_dir:
        os.remove(rp)
    extra.update({"tle": s["tle"], "tb": s["tb"] + p.stderr.count("Traceback"), "hash": s["final"][:16]})
    if turn_hashes:
        extra["turn_hashes"] = s["turn_hashes"]
    return common.row(job, res, extra)


def load_cache(path):
    c = {}
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if not r.get("fail"):
                    c[r["key"]] = r
    return c


def run_jobs(jobs, par=4, backend="fast", cache_path=None, use_cache=True, keep_dir=None, on_row=None,
             turn_hashes=False, pin=False):
    """Play jobs on `par` workers; returns rows in job order."""
    cache = load_cache(cache_path) if cache_path else {}
    rows = [None] * len(jobs)
    todo = queue.Queue()
    for i, j in enumerate(jobs):
        if use_cache and j["key"] in cache and not turn_hashes:
            r = dict(cache[j["key"]])
            for k in ("us", "opp", "map", "seat", "seed"):
                r[k] = j[k]
            if r.get("winner") is not None or r.get("cond"):
                r["us_w"] = r.get("winner") == j["seat"]
            r["cached"] = True
            rows[i] = r
            if on_row:
                on_row(r)
        else:
            todo.put(i)
    lock = threading.Lock()
    cfh = None
    if cache_path:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        cfh = open(cache_path, "a")

    cpus = sorted(os.sched_getaffinity(0))

    def loop(slot):
        w = Worker(cpus[slot % len(cpus)] if pin else None) if backend == "fast" else None
        try:
            while True:
                try:
                    i = todo.get_nowait()
                except queue.Empty:
                    return
                j = jobs[i]
                r = play_fast(w, j, keep_dir, turn_hashes) if w else play_cli(j, keep_dir, turn_hashes)
                r["cached"] = False
                rows[i] = r
                with lock:
                    if cfh and not r.get("fail"):
                        c = {k: v for k, v in r.items() if k != "turn_hashes"}
                        cfh.write(json.dumps(c) + "\n")
                        cfh.flush()
                    if on_row:
                        on_row(r)
        finally:
            if w:
                w.close()

    ts = [threading.Thread(target=loop, args=(k,)) for k in range(min(par, max(1, todo.qsize())))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if cfh:
        cfh.close()
    return rows


def expand_maps(o):
    maps = []
    if o.maps:
        maps += [m for m in o.maps.split(",") if m]
    if o.map_glob:
        for g in o.map_glob.split(","):
            maps += sorted(os.path.relpath(p, os.path.join(common.ROOT, "maps"))[:-6]
                           for p in glob.glob(os.path.join(common.ROOT, "maps", g + ".map26")))
    return maps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--us", required=True)
    ap.add_argument("--opp", required=True)
    ap.add_argument("--maps")
    ap.add_argument("--map-glob")
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--seats", default="A,B")
    ap.add_argument("--par", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--tle", type=int, default=10)
    ap.add_argument("--out")
    ap.add_argument("--backend", default="fast", choices=["fast", "cli"])
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--cache", default=common.CACHE)
    ap.add_argument("--keep-replays")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--pin", action="store_true", help="pin worker k to core k")
    o = ap.parse_args()
    jobs = common.make_jobs(o.us, o.opp, expand_maps(o), o.seats.split(","), common.seeds_of(o.seeds), o.tle)
    done = set()
    if o.out and os.path.exists(o.out):
        with open(o.out) as fh:
            for line in fh:
                r = json.loads(line)
                done.add((r["map"], r["seat"], int(r["seed"])))
    jobs = [j for j in jobs if (j["map"], j["seat"], j["seed"]) not in done]
    if o.keep_replays:
        os.makedirs(o.keep_replays, exist_ok=True)
    ofh = open(o.out, "a") if o.out else None
    t0 = time.perf_counter()
    n = [0]

    def on_row(r):
        n[0] += 1
        if ofh:
            ofh.write(json.dumps(r) + "\n")
            ofh.flush()
        if not o.quiet:
            print("%3d/%d %-24s %s s%-3d %s %-15s t%-4s %s%s" % (
                n[0], len(jobs), r["map"], r["seat"], r["seed"], "FAIL" if r.get("fail") else
                ("W" if r["us_w"] else "L"), r.get("cond"), r.get("turns"), "cached" if r.get("cached") else
                "%.1fs" % (r.get("wall_s") or 0), " " + r["err"][:80] if r.get("err") else ""), flush=True)

    rows = run_jobs(jobs, o.par, o.backend, o.cache, not o.no_cache,
                    o.keep_replays, on_row, pin=o.pin)
    wall = time.perf_counter() - t0
    played = [r for r in rows if not r.get("cached")]
    w = sum(1 for r in rows if r.get("us_w"))
    print("games %d (played %d, cached %d, failed %d)  us W %d/%d  wall %.1fs  played/min %.1f" % (
        len(rows), len(played), len(rows) - len(played), sum(1 for r in rows if r.get("fail")), w, len(rows), wall,
        len(played) / wall * 60 if wall > 0 else 0))


if __name__ == "__main__":
    main()
