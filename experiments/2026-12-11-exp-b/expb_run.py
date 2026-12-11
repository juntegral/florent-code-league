"""exp-b runner: games between bot folders, both seats per (map, seed), replay -> expb_metrics -> one JSONL row, replay deleted.

Usage: python3 -I expb_run.py --bots DIR --out OUT.jsonl --cells US:OPP,US:OPP,... --pairs N [--start K] [--jobs 4]
  DIR holds one folder per bot name (offense levels L0-L3 and defense variants D1/D2 from git archive of their commits,
  opponents from bots/arch/mk.py). Pair k uses the same map and seed in every cell (common random numbers): maps are
  drawn from maps/bank + maps/dev by a fixed RNG. Jobs are ordered pair-major (all cells of pair k before pair k+1),
  so a run cut short is still balanced. Rows already in OUT (same cell, pair, seat) are skipped (resume).
Row: {cell, us, opp, pair, map, seed, seat, winner_us (1/0/None), turns, win_condition, us: {...}, opp: {...},
      err_us, err_opp (stderr lines with Traceback / V16ERR / Error), secs}."""
import argparse
import json
import os
import queue
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import expb_metrics  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")


def map_list():
    ms = []
    for d in ("maps/bank", "maps/dev"):
        for n in sorted(os.listdir(os.path.join(ROOT, d))):
            if n.endswith(".map26"):
                ms.append(os.path.join(d, n))
    return ms


def pairs(n, start=0):
    rng = random.Random(20261211)
    ms = map_list()
    out = []
    for k in range(start + n):
        mp = rng.choice(ms)
        sd = rng.randint(1, 10 ** 6)
        if k >= start:
            out.append((k, mp, sd))
    return out


def errlines(txt):
    return [ln[:200] for ln in txt.splitlines() if ("Traceback" in ln or "V16ERR" in ln or "Error" in ln)][:5]


# EXPB_PIN=1: each game runs under `taskset -c <core>` on a core of its own (a free core taken from a pool of os.cpu_count()).
PIN = os.environ.get("EXPB_PIN") == "1"
CORES = queue.Queue()
for _c in range(os.cpu_count() or 1):
    CORES.put(_c)


def play(bots, us, opp, k, mp, sd, seat, scratch):
    a, b = (us, opp) if seat == "A" else (opp, us)
    rp = os.path.join(scratch, "%s_%s_%d_%s.replay26" % (us, opp, k, seat))
    core = CORES.get() if PIN else None
    try:
        return _play(bots, us, opp, k, mp, sd, seat, rp, core, a, b)
    finally:
        if core is not None:
            CORES.put(core)


def _play(bots, us, opp, k, mp, sd, seat, rp, core, a, b):
    t0 = time.time()
    pre = ["taskset", "-c", str(core)] if core is not None else []
    p = subprocess.run(pre + [FCODE, "run", os.path.join(bots, a), os.path.join(bots, b), os.path.join(ROOT, mp), "--seed",
                        str(sd), "--tle", "10", "--json", "--replay", rp], capture_output=True, text=True, timeout=1800)
    row = {"cell": "%s:%s" % (us, opp), "us": us, "opp": opp, "pair": k, "map": os.path.basename(mp), "seed": sd,
           "seat": seat, "secs": round(time.time() - t0, 1)}
    if core is not None:
        row["core"] = core
    try:
        m = expb_metrics.metrics(rp)
    except Exception as e:  # noqa: BLE001
        row["fail"] = "%s %s | %s" % (type(e).__name__, e, p.stdout[-300:] + p.stderr[-300:])
        return row
    finally:
        if os.path.exists(rp):
            os.remove(rp)
    o = "B" if seat == "A" else "A"
    row.update({"turns": m["turns"], "win_condition": m["win_condition"],
                "winner_us": None if m["winner"] is None else int(m["winner"] == seat), "us_m": m[seat], "opp_m": m[o]})
    # stderr is shared by both bots; attribute by the bot's own tag where it has one (V16ERR = our v16 family)
    row["err"] = errlines(p.stderr)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bots", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cells", required=True)
    ap.add_argument("--pairs", type=int, required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    cells = [tuple(c.split(":")) for c in a.cells.split(",")]
    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            for ln in f:
                r = json.loads(ln)
                if "fail" not in r:
                    done.add((r["cell"], r["pair"], r["seat"]))
    jobs = []
    for k, mp, sd in pairs(a.pairs, a.start):
        for us, opp in cells:
            for seat in ("A", "B"):
                if ("%s:%s" % (us, opp), k, seat) not in done:
                    jobs.append((us, opp, k, mp, sd, seat))
    scratch = tempfile.mkdtemp(prefix="expb_", dir=os.environ.get("EXPB_SCRATCH"))
    print("jobs", len(jobs), flush=True)
    n = 0
    t0 = time.time()
    with open(a.out, "a") as f, ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(play, a.bots, *j, scratch) for j in jobs]
        for fu in futs:
            try:
                row = fu.result()
            except Exception as e:  # noqa: BLE001
                row = {"fail": "%s %s" % (type(e).__name__, e)}
            f.write(json.dumps(row) + "\n")
            f.flush()
            n += 1
            if n % 50 == 0:
                print("%d/%d %.0fs" % (n, len(jobs), time.time() - t0), flush=True)
    print("done", n, "%.0fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
