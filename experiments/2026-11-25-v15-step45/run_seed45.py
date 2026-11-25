#!/usr/bin/env python3
"""Seeding step test (a)-(b) (docs/architecture-v15.md 6, 8 step 3; experiments/2026-11-22-rng-test/run_rng.py adapted):
our bot (A side) against the deterministic probe bots/_probe/early_sentinel.py (B side; no random, no unit id) on senja,
fano, dovre, hallands with match seeds 1, 2, 3, seed 1 twice (1b, the control of the control) and seed 1 under
PYTHONHASHSEED=0 and =1 (h0, h1). Our actions are read back from the local replay (tools/replay/branch.py build_script)
and matched across games by (kind, birth tile, order of birth on that tile), not by id (rng-test's keyed()).
Entries (scratch copies of mkbots45.py --seed-step):
  ship3       v15 SHIP3 (id seeding), cpu.soft_us 10^9: the control; it must differ across match seeds
  ship3d      SHIP3D (deterministic seeding and walk yield), cpu.soft_us 10^9
  ship3d_dft  SHIP3D with the entry's own cpu.soft_us (bots/v15/c_report_ship3d.py as copied)
  python3 -I run_seed45.py BOTS_V15_DIR WORK_DIR OUT.json [--jobs 2]
--tle 10 (the house rule), as rng-test did. At most 2 games at a time. Only failed commands print an EXIT line."""
import collections
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
ENTRIES = {"ship3": "id_base_s9.py", "ship3d": "id_Dbase_s9.py", "ship3d_dft": "c_report_ship3d.py"}
PROBE = "bots/_probe/early_sentinel.py"
MAPS = ["senja", "fano", "dovre", "hallands"]
SEEDS = [1, 2, 3, "1b", "h0", "h1"]


def run(job):
    bots, work, ent, mp, sd = job
    seed = sd if isinstance(sd, int) else 1
    out = os.path.join(work, "%s_%s_%s.replay26" % (ent, mp, sd))
    cmd = [FCODE, "run", os.path.join(bots, ENTRIES[ent]), PROBE, "maps/%s.map26" % mp, "--seed", str(seed), "--tle",
           "10", "--json", "--mark", "0", "--replay", out]
    env = dict(os.environ)
    if sd in ("h0", "h1"):
        env["PYTHONHASHSEED"] = sd[1]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env)
    if p.returncode != 0:
        print("EXIT %d %s" % (p.returncode, " ".join(cmd[1:])), flush=True)
        return job[2:], None, None
    res = json.loads(p.stdout.strip().splitlines()[-1])
    tb = sum(1 for ln in p.stderr.splitlines() if "Traceback" in ln)
    print("%s %s %s: winner %s turns %s tracebacks %d (%.1fs)" % (ent, mp, sd, res["winner"], res["turns"], tb,
                                                                 time.time() - t), flush=True)
    return job[2:], out, res


def keyed(sc):
    kinds, key, cnt = {}, {}, collections.Counter()
    for b in sorted(sc["born"]["A"], key=lambda b: (b[0], b[4])):
        r, kind, x, y, i = b
        k = cnt[(kind, x, y)]
        cnt[(kind, x, y)] += 1
        key[str(i)] = (kind, x, y, k)
        kinds[str(i)] = kind
    out = {}
    for r, units in sc["teams"]["A"].items():
        c = collections.Counter()
        for uid, acts in units.items():
            if kinds.get(uid) == "spike":
                continue
            for a in acts:
                c[(key.get(uid, ("?", 0, 0, 0)), tuple(a))] += 1
        out[int(r)] = c
    return out, key


def first_div(a, b):
    for r in range(0, max(list(a) + list(b) + [0]) + 1):
        if a.get(r, collections.Counter()) != b.get(r, collections.Counter()):
            return r
    return None


def fmt(item):
    ((kind, x, y, k), act), n = item
    return "%s@(%d,%d)#%d %s" % (kind, x, y, k, " ".join(str(v) for v in act))


def main():
    bots, work, outp = (os.path.abspath(a) for a in sys.argv[1:4])
    jobs_n = 2
    if "--jobs" in sys.argv:
        jobs_n = min(2, int(sys.argv[sys.argv.index("--jobs") + 1]))
    os.makedirs(work, exist_ok=True)
    jobs = [(bots, work, e, m, s) for e in ENTRIES for m in MAPS for s in SEEDS]
    with ThreadPoolExecutor(jobs_n) as ex:
        done = {j: (rp, res) for j, rp, res in ex.map(run, jobs)}
    rows = []
    for e in ENTRIES:
        for m in MAPS:
            data = {}
            for s in SEEDS:
                rp, res = done.get((e, m, s), (None, None))
                if rp is None:
                    continue
                sc = branch.build_script(rp, check_holdout=False)
                kd, key = keyed(sc)
                data[s] = (kd, [b[4] for b in sc["born"]["A"]], res["turns"], res["winner"])
            for s in (2, 3, "1b", "h0", "h1"):
                if 1 not in data or s not in data:
                    continue
                kd1, ids1, t1, w1 = data[1]
                kds, idss, ts, ws = data[s]
                fd = first_div(kd1, kds)
                row = {"entry": e, "map": m, "vs": "seed1 vs %s" % s, "first_div_round": fd, "turns": [t1, ts],
                       "winner": [w1, ws], "ids_equal": ids1 == idss, "n_units": len(ids1)}
                if fd is not None:
                    ca, cb = kd1.get(fd, collections.Counter()), kds.get(fd, collections.Counter())
                    row["only_seed1"] = [fmt(i) for i in (ca - cb).items()][:3]
                    row["only_other"] = [fmt(i) for i in (cb - ca).items()][:3]
                rows.append(row)
    json.dump(rows, open(outp, "w"), indent=1)
    print()
    print("%-10s %-8s %-14s %-9s %-11s %-9s %s" % ("entry", "map", "pair", "first", "turns", "ids=", "winner"))
    summ = collections.Counter()
    for r in rows:
        same = r["first_div_round"] is None
        summ[(r["entry"], same)] += 1
        print("%-10s %-8s %-14s %-9s %-11s %-9s %s %s" % (
            r["entry"], r["map"], r["vs"], "same" if same else r["first_div_round"], "%d/%d" % tuple(r["turns"]),
            r["ids_equal"], "/".join(r["winner"]),
            ("| " + "; ".join(r.get("only_seed1", [])[:1]) + " <> " + "; ".join(r.get("only_other", [])[:1])) if not same
            else ""))
    print()
    for e in ENTRIES:
        print("%-10s pairs with our actions the same in every round: %d / %d" % (
            e, summ[(e, True)], summ[(e, True)] + summ[(e, False)]))


if __name__ == "__main__":
    main()
