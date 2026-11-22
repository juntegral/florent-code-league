#!/usr/bin/env python3
"""Test 3b: the upload entries of server 10 (bots/v11/main.py, SHIP), server 11 (bots/v12/main.py, SHIP2) and server 12
(bots/v13/main.py, SHIP3) on the same seed and map against the deterministic probe (bots/_probe/early_sentinel.py); first round
where our actions differ between two entries (same seed => same unit ids, so the id is not the cause here). Local runs only.
  python3 -I experiments/2026-11-22-rng-test/run_code.py"""
import collections, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
from run_rng import keyed, first_div, fmt, FCODE, WORK  # noqa: E402
ENT = {"v11": "bots/v11/main.py", "v12": "bots/v12/main.py", "v13": "bots/v13/main.py"}
MAPS = ["senja", "fano", "dovre", "hallands"]
SEEDS = [1, 2]

def run(job):
    e, m, s = job
    out = os.path.join(WORK, "code_%s_%s_%d.replay26" % (e, m, s))
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return job, out
    cmd = [FCODE, "run", ENT[e], "bots/_probe/early_sentinel.py", "maps/%s.map26" % m, "--seed", str(s), "--tle", "10", "--json", "--mark", "0", "--replay", out]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if p.returncode:
        print("EXIT %d %s" % (p.returncode, " ".join(cmd[1:]))); return job, None
    print(e, m, s, json.loads(p.stdout.strip().splitlines()[-1])["turns"], flush=True)
    return job, out

def first_conv(kd):
    for r in sorted(kd):
        for (k, act), n in kd[r].items():
            if act[0] == "build" and act[1] == "conveyor":
                return r, "%s@(%d,%d)#%d" % k + " " + " ".join(map(str, act))
    return None

def main():
    os.makedirs(WORK, exist_ok=True)
    jobs = [(e, m, s) for e in ENT for m in MAPS for s in SEEDS]
    with ThreadPoolExecutor(2) as ex:
        done = dict(ex.map(run, jobs))
    print("%-8s %-4s %-9s %-6s %s" % ("map", "seed", "pair", "first", "difference at first (only in first entry <> only in second)"))
    for m in MAPS:
        for s in SEEDS:
            kd = {}
            for e in ENT:
                kd[e], _ = keyed(branch.build_script(done[(e, m, s)], check_holdout=False))
            for a, b in (("v11", "v12"), ("v12", "v13"), ("v11", "v13")):
                fd = first_div(kd[a], kd[b])
                d = ""
                if fd is not None:
                    ca, cb = kd[a][fd], kd[b][fd]
                    d = "; ".join(fmt(i) for i in (ca - cb).items())[:90] + " <> " + "; ".join(fmt(i) for i in (cb - ca).items())[:90]
                print("%-8s %-4d %-9s %-6s %s" % (m, s, a + "/" + b, fd, d))
            print("   first conveyor: " + " | ".join("%s %s" % (e, first_conv(kd[e])) for e in ENT))
main()
