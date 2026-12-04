#!/usr/bin/env python3
"""BOTDIR against every TF puppet in puppets/ (mkpup_tf.py), BOTDIR in the seat we held in the source server game.
  python3 -I experiments/2026-12-04-tfpup/run_tf.py BOTDIR OUTDIR [-P N] [--maps M ...] [--seeds 1 ...] [--base DIR]
BOTDIR: a bot folder (main.py with Player), e.g. bots/v16, or the word "idle" (a core that does nothing: the puppet's
unobstructed economy, for the fidelity check). OUTDIR (scratch, outside the repo): puppet folders OUTDIR/pup/<slug>,
replays OUTDIR/rep/, one JSON line per game appended to OUTDIR/res.jsonl.
Puppet = experiments/2026-12-02-v140-landing-zone/pup_main140.py as main.py next to a copy of the base bot (real_main.py;
it plays the puppet's core after the server game's last round and any builder whose script ran out). Base: --base DIR,
else OUTDIR/up/v75 built by experiments/2026-11-29-v37/mkup.py --src bots/v15 (the base every older puppet used).
Games: fcode run A B maps/<map>.map26 --seed S --tle 10 --json --replay. Per game one line: map, seat, W/L, win condition,
turns, our Ti collected, puppet Ti collected, our tracebacks / TLE turns, then the puppet's Ti collected at r200/500/1000
against TF's server numbers (fidelity) and the puppet's error marks. A "*" after the turns: the local game outlasted the
server game, so its end was played against the base bot's core (TF's script had run out). Fidelity detail: fid.py OUTDIR."""
import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = '/home/user/florent-code-league/.claude/worktrees/agent-af1f2c73393cdf4cd/experiments/2026-12-04-tfpup'
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import decode  # noqa: E402
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

FCODE = '/home/user/florent-code-league/.venv/bin/fcode'
MAPS = os.path.join(ROOT, "maps")
PUPMAIN = os.path.join(ROOT, "experiments", "2026-12-02-v140-landing-zone", "pup_main140.py")
CHECK = (200, 500, 1000)
KEYS = ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware", "spikeaware", "patient", "avoid")
IDLE = "from fcode import EntityType\n\n\nclass Player:\n    def run(self, ct):\n        pass\n"


def base_dir(a):
    if a.base:
        return os.path.abspath(a.base)
    b = os.path.join(a.out, "up", "v75")
    if not os.path.isfile(os.path.join(b, "main.py")):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "experiments", "2026-11-29-v37", "mkup.py"),
                        os.path.join(a.out, "up"), "--src", os.path.join(ROOT, "bots", "v15")],
                       cwd=ROOT, check=True, capture_output=True)
    return b


def build_puppet(sc, base, dst):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst, ignore=shutil.ignore_patterns("__pycache__"))
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(PUPMAIN, os.path.join(dst, "main.py"))
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    keep = {k: sc[k] for k in KEYS if k in sc}
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep},
              open(os.path.join(dst, "pup_cfg.json"), "w"), separators=(",", ":"))


def play(job):
    a, bot, slug, sc, seed = job
    seat, m = sc["seat"], sc["map"]
    pd = os.path.join(a.out, "pup", slug)
    A, B = (bot, pd) if seat == "A" else (pd, bot)
    rep = os.path.join(a.out, "rep", "%s_%s_%d.replay26" % (os.path.basename(bot.rstrip("/")), slug, seed))
    p = subprocess.run([FCODE, "run", A, B, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=3600)
    d = {"bot": bot, "pup": slug, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        d.update({"fail": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    d.update({"win": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
              "us_ti": res.get(seat.lower() + "_titanium_collected"), "pup_ti": res.get(o.lower() + "_titanium_collected"),
              "tb": p.stderr.count("Traceback"), "tle": 0, "pup_err": 0})
    try:
        dd = decode.decode(rep)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                d["tle"] += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] == seat:
                    d["tb"] += e[5].count("Traceback")
                else:
                    d["pup_err"] += e[5].count("pup err") + e[5].count("Traceback")
        T = len(dd["rounds"])
        d["pup_ti_at"] = {str(r): dd["rounds"][min(r, T - 1)][o].get("titanium_collected") for r in CHECK}
        d["us_ti_at"] = {str(r): dd["rounds"][min(r, T - 1)][seat].get("titanium_collected") for r in CHECK}
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:120]
    d["srvti"] = sc.get("srvti")
    d["srv"] = sc.get("server")
    return d


def line(d):
    if d.get("fail"):
        return "%-9s %s %-22s FAIL %s" % (d["map"], d["seat"], d["pup"], d["fail"][-120:].replace("\n", " | "))
    pa, st = d.get("pup_ti_at") or {}, d.get("srvti") or {}
    fid = " ".join("%s/%s" % (pa.get(str(r), "-"), (st.get(str(r)) or ["-"])[0]) for r in CHECK)
    post = "*" if (d["turns"] or 0) > ((d.get("srv") or {}).get("turns") or 1000) else " "
    return "%-9s %s %-17s %s %-18s r%-4s%s us %5s pup %5s tb %d tle %d | pup/TFsrv Ti@200,500,1000 %s | srv %s %s r%s pup_err %d" % (
        d["map"], d["seat"], d["pup"], "W" if d["win"] else "L", d["cond"], d["turns"], post, d["us_ti"], d["pup_ti"], d["tb"],
        d["tle"], fid, (d.get("srv") or {}).get("winner"), (d.get("srv") or {}).get("cond"), (d.get("srv") or {}).get("turns"),
        d["pup_err"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bot")
    ap.add_argument("out")
    ap.add_argument("-P", type=int, default=2)
    ap.add_argument("--maps", nargs="*")
    ap.add_argument("--pups", nargs="*", help="slugs (default: all in puppets/)")
    ap.add_argument("--seeds", nargs="*", type=int, default=[1])
    ap.add_argument("--base")
    ap.add_argument("--pupdir", default=os.path.join(HERE, "puppets"))
    a = ap.parse_args()
    a.out = os.path.abspath(a.out)
    assert not a.out.startswith(ROOT + "/"), "OUTDIR must be outside the repo (replays are not committed)"
    os.makedirs(os.path.join(a.out, "rep"), exist_ok=True)
    if a.bot == "idle":
        bot = os.path.join(a.out, "idle")
        os.makedirs(bot, exist_ok=True)
        open(os.path.join(bot, "main.py"), "w").write(IDLE)
    else:
        bot = os.path.abspath(a.bot)
    base = base_dir(a)
    jobs = []
    for n in sorted(os.listdir(a.pupdir)):
        if not n.endswith(".json.gz"):
            continue
        slug = n[:-8]
        sc = json.loads(gzip.open(os.path.join(a.pupdir, n)).read())
        if (a.maps and sc["map"] not in a.maps) or (a.pups and slug not in a.pups):
            continue
        build_puppet(sc, base, os.path.join(a.out, "pup", slug))
        for s in a.seeds:
            jobs.append((a, bot, slug, sc, s))
    print("games %d bot %s base %s" % (len(jobs), bot, base), flush=True)
    W = net = tb = tle = 0
    with ThreadPoolExecutor(a.P) as ex, open(os.path.join(a.out, "res.jsonl"), "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(line(d), flush=True)
            if not d.get("fail"):
                W += d["win"]
                net += (d["us_ti"] or 0) - (d["pup_ti"] or 0)
                tb += d["tb"]
                tle += d["tle"]
    print("SUMMARY bot %s: wins %d/%d, sum(our Ti - puppet Ti) %+d, tracebacks %d, tle %d" % (
        os.path.basename(bot.rstrip("/")), W, len(jobs), net, tb, tle), flush=True)


if __name__ == "__main__":
    main()
