#!/usr/bin/env python3
"""Paired local games for v135 (docs/build-v135-relink-2026-12-02.md).

  python3 -I run135.py SCRATCH JOBS.txt OUT.jsonl [--par 2] [--keep]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up. OPP: rusht | cutt | spiker | sentry
(SCRATCH/arch/<opp>), mirror (SCRATCH/up/base), or pup:<slug> (a server puppet built on SCRATCH/up/base under
SCRATCH/pup/<slug>; looked up in every experiments/*/puppets folder, newest first; run130's puppet mains).
Per game: our W/L (our seat), condition, turns, Ti collected us / them at r200 / r500 / end, tracebacks, our TLE turns,
puppet errors, the relink census of our side (measure.one: abandoned Ti harvester-rounds, cut events, relinked share,
ore down rounds before r500 near (<=4) / far, recovered share), and the v135 marks (DL line.reconnect ...).
The replay is deleted after reading unless --keep."""
import glob
import gzip
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import decode as D  # noqa: E402
import measure  # noqa: E402

V126 = os.path.join(ROOT, "experiments", "2026-12-01-v126-fano-rush")
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
PUPS = sorted(glob.glob(os.path.join(ROOT, "experiments", "*", "puppets")), reverse=True)
KEEP = "--keep" in sys.argv
KEYS = ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware", "spikeaware")
MARKS = ("line.reconnect take", "line.reconnect done", "line.reconnect seal", "line.reconnect retake",
         "line.reconnect preempt", "line.relink build", "spike.unspike trunk", "spike.unspike relay")


def board(path):
    sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
    import run103
    return run103.board(run103.mapcodec.read(path))


def pup_dir(S, slug):
    dst = os.path.join(S, "pup", slug)
    if os.path.exists(os.path.join(dst, "pup_cfg.json")):
        return dst
    for d in PUPS:
        p = os.path.join(d, slug + ".json.gz")
        if os.path.exists(p):
            sc = json.loads(gzip.open(p).read())
            break
    else:
        raise SystemExit("no puppet " + slug)
    tmp = dst + ".tmp%d" % os.getpid()
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(os.path.join(S, "up", "base"), tmp)
    os.rename(os.path.join(tmp, "main.py"), os.path.join(tmp, "real_main.py"))
    shutil.copy(os.path.join(V126, "pup_main126.py" if "lsd" in sc else "pup_main126g.py"), os.path.join(tmp, "main.py"))
    w, h, rows, _ = board(os.path.join(MAPS, sc["map"] + ".map26"))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    keep = {k: sc[k] for k in KEYS if k in sc}
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(tmp, "pup_cfg.json"), "w"),
              separators=(",", ":"))
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        shutil.rmtree(dst, ignore_errors=True)
        os.rename(tmp, dst)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    return dst


def census(rep, seat):
    m = measure.one(rep, seat)
    ev = [e for e in m["events"] if e["cause"] == "destroyed"]
    nh = sum(len(e["hids"]) for e in ev)
    rel = [x["after"] for e in ev for x in e["rel"].values() if "after" in x]
    near = far = rec = n = 0
    for o in m["ores"]:
        if o["ore"] != "Ti":
            continue
        for dn in o["down"]:
            s, e_ = dn[0], dn[1]
            if s >= 500:
                continue
            n += 1
            rec += e_ is not None
            ee = 500 if e_ is None else min(e_, 500)
            if o["dist"] <= 4:
                near += max(0, ee - s)
            else:
                far += max(0, ee - s)
    return {"aband_ti": m["aband_ti"], "never_ti": m["never_ti"], "cuts": len(ev), "harv_cut": nh,
            "relinked": len(rel), "rel_rounds": sorted(rel), "down500_near": near, "down500_far": far,
            "down_n": n, "down_rec": rec, "tc200": m["tc200"], "tc500": m["tc500"], "tc_end": m["tc_end"],
            "op_tc200": m["opp_tc200"]}


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "base")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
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
    if us.endswith("log"):
        with open(rep + ".err", "w") as f:
            f.write(p.stderr)
    try:
        dd = D.decode(rep, with_entities=True)
        tle = pe = 0
        mk = {}
        lines = []
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback")
                for k in MARKS:
                    c = e[5].count("DL " + k)
                    if c:
                        mk[k] = mk.get(k, 0) + c
                        mk.setdefault(k + "_r", e[0])
                for ln in e[5].splitlines():
                    if "DL line.reconnect" in ln and len(lines) < 60:
                        lines.append(ln)
        d["tle"] = tle
        d["pup_err"] = pe
        d["mk"] = mk
        d["rc_lines"] = lines
        d.update(census(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["dec_err"] = repr(ex)
    if not KEEP:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


def main():
    S, jobs, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 2
    todo = []
    for ln in open(jobs):
        p = ln.split()
        if len(p) == 5 and not ln.startswith("#"):
            todo.append((p[0], p[1], p[2], p[3], int(p[4])))
    done = set()
    if os.path.exists(out):
        for ln in open(out):
            try:
                x = json.loads(ln)
                done.add((x["us"], x["opp"], x["map"], x["seat"], x["seed"]))
            except (ValueError, KeyError):
                pass
    todo = [t for t in todo if t not in done]
    for t in todo:
        if t[1].startswith("pup:"):
            pup_dir(S, t[1][4:])
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, [(S, t) for t in todo]):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print("%s %s %s %s %d %s ti=%s/%s ab=%s down=%s/%s mk=%s tb=%s tle=%s" % (
                d["us"], d["opp"], d["map"], d["seat"], d["seed"], "W" if d.get("us_w") else "L", d.get("us_ti"),
                d.get("op_ti"), d.get("aband_ti"), d.get("down500_near"), d.get("down500_far"),
                {k: v for k, v in d.get("mk", {}).items() if not k.endswith("_r")}, d.get("tb"), d.get("tle")), flush=True)


if __name__ == "__main__":
    main()
