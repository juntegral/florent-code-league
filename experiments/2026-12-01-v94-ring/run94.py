#!/usr/bin/env python3
"""v94 runner: one pool for puppet games and RUSHT / CUTT / mirror games, results in our seat (us W/L).
  python3 -I run94.py UP SCR JOBFILE [PAR]
UP: upload-shaped folders (v75 = base, arms from mk94.py, rusht, cutt). JOBFILE lines:
  pup SLUG SEED ARM            (puppet SLUG from puppets/ here or the gauntlet's; we play its "seat")
  vs MAP SEAT SEED OPP ARM     (ARM in SEAT, OPP folder in the other seat)
One JSON line per game to stdout: job, us, win (1/0), cond, turns, ti_us, ti_them, tb, tle, pup_err, ring / icpt marks
(count and first round) of our team."""
import gzip
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GA = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
src = open(os.path.join(GA, "run.py")).read()
src = src[:src.index("\ndef build_old(")]
G = {"__file__": os.path.join(GA, "run.py"), "__name__": "gauntlet_run"}
exec(compile(src, "run.py", "exec"), G)
build_puppet, FCODE, MAPS = G["build_puppet"], G["FCODE"], G["MAPS"]
import decode  # noqa: E402

PUPDIRS = [os.path.join(HERE, "puppets"), os.path.join(GA, "puppets"),
           os.path.join(ROOT, "experiments", "2026-12-01-v87-sognefjord-clankers", "puppets")]
up, scr, jf = sys.argv[1:4]
par = int(sys.argv[4]) if len(sys.argv) > 4 else 4
os.makedirs(os.path.join(scr, "rep"), exist_ok=True)
jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
lock = threading.Lock()
built = {}


def puppet(slug):
    with lock:
        if slug in built:
            return built[slug]
        for d in PUPDIRS:
            p = os.path.join(d, slug + ".json.gz")
            if os.path.exists(p):
                sc = json.loads(gzip.open(p).read())
                dst = os.path.join(scr, "pup", slug)
                build_puppet(slug, sc, os.path.join(up, "v75"), dst)
                built[slug] = (sc, dst)
                return built[slug]
    raise SystemExit("no puppet " + slug)


def one(j):
    if j[0] == "pup":
        slug, seed, arm = j[1], j[2], j[3]
        sc, pdir = puppet(slug)
        m, us, opp = sc["map"], sc["seat"], pdir
    else:
        m, us, seed, oname, arm = j[1:6]
        opp = os.path.join(up, oname)
    me = os.path.join(up, arm)
    a, b = (me, opp) if us == "A" else (opp, me)
    tag = "_".join(j).replace("/", "-")
    rep = os.path.join(scr, "rep", tag + ".replay26")
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    th = "B" if us == "A" else "A"
    out = {"job": " ".join(j), "map": m, "us": us, "arm": arm}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        out["err"] = (p.stdout + p.stderr)[-300:]
        return out
    out.update({"win": 1 if res.get("winner") == us else 0, "cond": res.get("win_condition"), "turns": res.get("turns"),
                "ti_us": res.get("%s_titanium_collected" % us.lower()),
                "ti_them": res.get("%s_titanium_collected" % th.lower())})
    tb = tle = pe = 0
    mk = {"ring": [], "icpt": []}
    try:
        d = decode.decode(rep)
        for e in d["events"]:
            if e[1] == "tle" and e[3] == us:
                tle += 1
            if e[1] in ("stdout", "stdout_error"):
                if e[3] == us:
                    if "Traceback" in e[5]:
                        tb += 1
                    for ln in e[5].splitlines():
                        if ln.startswith("DL land.ring spike") or ln.startswith("DL land.ring mine"):
                            mk["ring"].append(e[0])
                        elif ln.startswith("DL land.intercept spike"):
                            mk["icpt"].append(e[0])
                elif j[0] == "pup":
                    pe += e[5].count("pup err")
    except Exception as ex:  # noqa: BLE001
        out["decode_err"] = str(ex)[:80]
    out.update({"tb": tb, "tle": tle, "pup_err": pe, "ring": len(mk["ring"]), "ring_r": mk["ring"][:1],
                "icpt": len(mk["icpt"]), "icpt_r": mk["icpt"][:1]})
    try:
        os.remove(rep) if os.environ.get("KEEPREP") is None and out["ring"] == 0 and out["icpt"] == 0 else None
    except OSError:
        pass
    return out


with ThreadPoolExecutor(par) as ex:
    for o in ex.map(one, jobs):
        print(json.dumps(o), flush=True)
