#!/usr/bin/env python3
"""Tests 1-2 of the rng question: bots/v14 c_report_base / c_diag_cpu / c_diag_seed (A side) against a deterministic probe (B side)
on 4 combat maps with match seeds 1, 2, 3 (and seed 1 twice as the control). Our actions are read back from the local replay
(tools/replay/branch.py build_script) and matched across seeds by (kind, birth tile, order of birth on that tile), not by id.
  python3 -I experiments/2026-11-22-rng-test/run_rng.py [--jobs 2]
Writes results.json here; replays stay in the scratch folder. Only failed commands print an EXIT line. Local runs only."""
import argparse, collections, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402

WORK = "/tmp/claude-0/rng"
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
ENTRIES = {"base": "bots/v14/c_report_base.py", "cpu": "bots/v14/c_diag_cpu.py", "seed": "bots/v14/c_diag_seed.py", "noyield": "bots/v14/c_diag_noyield.py"}
PROBES = {"sentinel": "bots/_probe/early_sentinel.py", "v4d": "bots/v4d/c_report.py"}
MAPS = ["senja", "fano", "dovre", "hallands"]
SEEDS = [1, 2, 3, "1b"]


def run(job):
    ent, probe, mp, sd = job
    seed = 1 if sd == "1b" else sd
    out = os.path.join(WORK, "%s_%s_%s_%s.replay26" % (ent, probe, mp, sd))
    cmd = [FCODE, "run", ENTRIES[ent], PROBES[probe], "maps/%s.map26" % mp, "--seed", str(seed), "--tle", "10", "--json",
           "--mark", "0", "--replay", out]
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return job, out
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        print("EXIT %d %s" % (p.returncode, " ".join(cmd[1:])), flush=True)
        return job, None
    res = json.loads(p.stdout.strip().splitlines()[-1])
    print("%s %s %s %s: winner %s turns %s (%.1fs)" % (ent, probe, mp, sd, res["winner"], res["turns"], time.time() - t), flush=True)
    return job, out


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
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    jobs = [(e, p, m, s) for e in ENTRIES for p in PROBES for m in MAPS for s in SEEDS]
    with ThreadPoolExecutor(a.jobs) as ex:
        done = dict(ex.map(run, jobs))
    rows = []
    for e in ENTRIES:
        for p in PROBES:
            for m in MAPS:
                data = {}
                for s in SEEDS:
                    rp = done.get((e, p, m, s))
                    if rp is None:
                        continue
                    sc = branch.build_script(rp, check_holdout=False)
                    kd, key = keyed(sc)
                    ids = [b[4] for b in sc["born"]["A"]]
                    data[s] = (kd, key, ids, sc["born"]["A"])
                for s in (2, 3, "1b"):
                    if 1 not in data or s not in data:
                        continue
                    kd1, _, ids1, born1 = data[1]
                    kds, _, idss, borns = data[s]
                    fd = first_div(kd1, kds)
                    row = {"entry": e, "probe": p, "map": m, "vs": "seed1 vs %s" % s, "first_div_round": fd,
                           "ids_equal": ids1 == idss, "n_ids": len(ids1), "ids_a": ids1[:6], "ids_b": idss[:6]}
                    if fd is not None:
                        ca, cb = kd1.get(fd, collections.Counter()), kds.get(fd, collections.Counter())
                        row["only_seed1"] = [fmt(i) for i in (ca - cb).items()][:3]
                        row["only_other"] = [fmt(i) for i in (cb - ca).items()][:3]
                    rows.append(row)
    json.dump(rows, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("%-5s %-8s %-8s %-12s %-6s %-5s" % ("entry", "probe", "map", "pair", "first", "ids="))
    for r in rows:
        print("%-5s %-8s %-8s %-12s %-6s %-5s %s" % (r["entry"], r["probe"], r["map"], r["vs"], r["first_div_round"], r["ids_equal"],
                                                    ("| " + "; ".join(r.get("only_seed1", [])[:1]) + " <> " + "; ".join(r.get("only_other", [])[:1])) if r["first_div_round"] is not None else ""))


if __name__ == "__main__":
    main()
