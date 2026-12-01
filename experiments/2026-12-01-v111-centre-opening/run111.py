#!/usr/bin/env python3
"""Paired local games for v111 (docs/build-v111-centre-opening-2026-12-01.md); run103.py's job form and opponents, with
the opening's economy numbers.
  python3 -I run111.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--max N]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up; OPP: rusht|cutt|spiker|sentry (SCRATCH/arch),
mirror (SCRATCH/up/v75 = the base), or pup:<slug> (a puppet, run103.py's puppet folders and builder).
Per game (us terms): us_w, cond, turns, Ti collected us / them, Tracebacks, TLE turns; from the replay: our connected
harvesters (harvester -> belts -> core, graphfeat.flow_graph, = trunk lines.py conn) at r60 / r100 and theirs, our Ti
collected at r100 / r200 / end, our first harvester round; the race marks (src of the seat order, race-drop reasons and
rounds). The replay is deleted after decoding."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
import decode as D  # noqa: E402
import graphfeat as G  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"


def _pup_dir(S, slug):
    import run103  # noqa: E402  (its main is guarded)
    return run103.pup_dir(S, slug)


def conn(st, X):
    g = G.flow_graph(st, X)
    reach = G._reach_core(g)
    return sum(1 for p, k in g["nodes"].items() if k == "harvester" and p in reach)


def econ(rep, seat):
    o = "B" if seat == "A" else "A"
    out = {}
    for st in G.iter_states(rep):
        if st.r in (60, 100):
            out["c%d" % st.r] = conn(st, seat)
            out["oc%d" % st.r] = conn(st, o)
        if st.r >= 100:
            break
    d = D.decode(rep, with_entities=True)
    T = d["result"]["turns"]
    out["ti"] = [d["rounds"][min(r, T - 1)][seat]["titanium_collected"] for r in (100, 200, T - 1)]
    fh = [l["born"] for l in d["lifetimes"] if l["team"] == seat and l["kind"] == "harvester"]
    out["h1"] = min(fh) if fh else None
    return out


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = _pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=3600)
    d = {"us": us, "opp": opp, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        d.update({"fail": True, "out": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    d.update({"us_w": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
              "us_ti": res.get(seat.lower() + "_titanium_collected"), "op_ti": res.get(o.lower() + "_titanium_collected"),
              "tb": p.stderr.count("Traceback")})
    tle = 0
    marks = []
    try:
        for e in D.decode(rep, with_entities=False)["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error") and e[3] == seat:
                d["tb"] += e[5].count("Traceback")
                for ln in e[5].splitlines():
                    if ln.startswith("race-drop") or (ln.startswith("race ") and " core " in ln):
                        marks.append(ln[:90])
        d.update(econ(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:120]
    d["tle"] = tle
    d["marks"] = marks[:12]
    try:
        os.remove(rep)
    except OSError:
        pass
    return d


def main():
    S, jobs_f, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 2
    done = set()
    if os.path.exists(out):
        for line in open(out):
            o = json.loads(line)
            done.add((o["us"], o["opp"], o["map"], o["seat"], int(o["seed"])))
    jobs = []
    for line in open(jobs_f):
        f = line.split()
        if len(f) == 5:
            k = (f[0], f[1], f[2], f[3], int(f[4]))
            if k not in done:
                jobs.append((S, k))
    if "--max" in sys.argv:
        jobs = jobs[:int(sys.argv[sys.argv.index("--max") + 1])]
    for j in jobs:
        if j[1][1].startswith("pup:"):
            _pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(d["us"], d["opp"], d["map"], d["seat"], d["seed"], "W" if d.get("us_w") else "L", d.get("c60"),
                  d.get("c100"), d.get("ti"), flush=True)


if __name__ == "__main__":
    main()
