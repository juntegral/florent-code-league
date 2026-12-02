#!/usr/bin/env python3
"""Paired local games for v129: experiments/2026-12-01-v122-sognefjord-tf/run122.py with this folder's puppets first
(then v123's / v126's and the older puppet folders).
  python3 -I run129.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run122)
Puppets of this folder are played by pup_main129.py (lsd + mineaware + spikeaware in one main) and keep the flags
"mineaware" / "spikeaware" in pup_cfg (run122 / run126 dropped them); built under SCRATCH/pup129 (the base bot
SCRATCH/up/v75 as real_main). Puppets of the older folders: pup_main126.py / pup_main126g.py as run126."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf"))
import run122  # noqa: E402

for _d in ("experiments/2026-11-30-v80-tjorn/puppets", "experiments/2026-12-01-v123-tjorn-fable/puppets",
           "experiments/2026-12-01-v126-fano-rush/puppets", "experiments/2026-12-02-v129-tjorn-choke/puppets"):
    if os.path.isdir(os.path.join(ROOT, _d)):
        run122.R.PUPS.insert(0, _d)

_R = run122.R
V126 = os.path.join(ROOT, "experiments", "2026-12-01-v126-fano-rush")


def _build(sc, basedir, dst, mine):
    import json
    import shutil
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst, ignore=shutil.ignore_patterns("__pycache__"))
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    if mine:
        pm = os.path.join(HERE, "pup_main129.py")
    else:
        pm = os.path.join(V126, "pup_main126.py" if "lsd" in sc else "pup_main126g.py")
    shutil.copy(pm, os.path.join(dst, "main.py"))
    w, h, rows, _ = _R.board(_R.mapcodec.read(os.path.join(_R.MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware", "spikeaware")
            if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


def _pd(S, slug):
    import gzip
    import json
    dst = os.path.join(S, "pup129", slug)
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        for d in _R.PUPS:
            p = os.path.join(ROOT, d, slug + ".json.gz")
            if os.path.exists(p):
                _build(json.loads(gzip.open(p).read()), os.path.join(S, "up", "v75"), dst,
                       d.endswith("2026-12-02-v129-tjorn-choke/puppets"))
                break
    return dst


_R.pup_dir = _pd

# v129 extras per game: the pocket marks of our seat (DL pocket.spike <method>: count, first round) and the pocket's
# tiles - for seat A T (7,10) / S (8,10), seat B (14,10) / (13,10): the first round an enemy building stands on T or S
# and its kind, and the life of our spike on S.
POCKET = {"A": ((7, 10), (8, 10)), "B": ((14, 10), (13, 10))}
KEEP = "--keep" in sys.argv


def play(job):
    """Lean (v129): one fcode game and ONE decode of its replay (run122's tempo / counts / osc decodes are skipped: on
    a shared 4-core box they took most of a game's wall time). Fields: us_w, cond, turns, us_ti, op_ti, tb (tracebacks
    in our stdout), tle (our turns over the limit), pup_err, pocket (marks and pocket tiles, above)."""
    import json
    import subprocess
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = _R.pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "mirror") if os.path.isdir(os.path.join(S, "up", "mirror")) else os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([_R.FCODE, "run", a, b, os.path.join(_R.MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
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
    pk = {}
    tle = pe = 0
    try:
        dd = run122.D.decode(rep, with_entities=True)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback") + e[5].count("V3ERR")
                if "DL pocket.spike" in e[5]:
                    for ln in e[5].splitlines():
                        if ln.startswith("DL pocket.spike "):
                            k = ln.split()[2]
                            pk[k] = pk.get(k, 0) + 1
                            pk.setdefault(k + "_r", e[0])
        if m == "tjorn":
            T, Sx = POCKET[seat]
            for l in dd["lifetimes"]:
                xy = (l["x"], l["y"])
                if l["team"] == o and l["kind"] != "builder_bot" and xy in (T, Sx):
                    pk.setdefault("en_" + ("T" if xy == T else "S"), "%s@r%s-%s" % (l["kind"], l["born"], l["died"]))
                if l["team"] == seat and l["kind"] == "spike" and xy == Sx:
                    pk.setdefault("our_S", "r%s-%s" % (l["born"], l["died"]))
    except Exception as ex:  # noqa: BLE001
        pk["err"] = str(ex)[:60]
    d["pocket"] = pk
    d["tle"] = tle
    d["pup_err"] = pe
    if not KEEP:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


run122.play = play

if __name__ == "__main__":
    run122.main()
