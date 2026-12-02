"""Score race orders with the real engine (docs/build-own-econ-plan-2026-12-02.md).

A candidate is one seat order (race_sched format: spawns, deaths, ops per builder) for one map and one seat. It is
played the way the switch plays it: a copy of BASE (an upload folder of bots/v15, `mkup.py --src bots/v15`) whose
race_sched_own.py holds the candidate and whose mapcfg.py turns race.alt "own" on for that seat, against an idle bot
(or OPP). The race maps' two sides never meet, so the end tuple against an idle bot is the server tuple
(docs/build-v90-tf-inari-varanger-2026-12-01.md 2절).

Result row: tuple (titanium collected, harvesters, titanium stored) at the last round, Traceback count, TLE turns,
the race-alt marks, optionally the per-round curve.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

FCODE = os.environ.get("FCODE", "/home/user/florent-code-league/.venv/bin/fcode")
MAPS = os.path.join(ROOT, "maps")
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"
ON = 'MAPCFG["%s@%d,%d"] = dict(MAPCFG.get("%s@%d,%d", {}), **{"race.alt": "own"})'


def seat_of(core, cores):
    """'A' when core is the first (team A) core of the map."""
    return "A" if tuple(core) == tuple(cores[0]) else "B"


def make_bot(base, out, orders):
    """orders: {map: {(cx, cy): seat}}; writes a copy of BASE with these orders switched on."""
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(base, out)
    sched = {m: {c: dict(s, alt="own") for c, s in v.items()} for m, v in orders.items()}
    open(os.path.join(out, "race_sched_own.py"), "w").write('"""own candidate"""\n\nSCHEDS_OWN = %r\n' % (sched,))
    with open(os.path.join(out, "mapcfg.py"), "a") as f:
        f.write("\n")
        for m, v in orders.items():
            for (cx, cy) in v:
                f.write(ON % (m, cx, cy, m, cx, cy) + "\n")
    return out


def idle_dir(scr):
    d = os.path.join(scr, "idle")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "main.py")
    if not os.path.exists(p):
        open(p, "w").write(IDLE)
    return d


def play(bot, mapname, seat, scr, opp=None, seed=1, curve=False, keep_replay=None, marks=True):
    """Play BOT (a folder) in SEAT ('A'/'B') on MAP against OPP (default idle). Returns the result row."""
    opp = opp or idle_dir(scr)
    fd, rep = tempfile.mkstemp(suffix=".replay26", dir=scr)
    os.close(fd)
    a, b = (bot, opp) if seat == "A" else (opp, bot)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, mapname + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    out = p.stderr + p.stdout
    tb = sum(1 for x in out.splitlines() if "Traceback" in x)
    try:
        dd = decode.decode(rep, with_entities=True)
    except Exception as e:  # noqa: BLE001
        os.remove(rep)
        return {"map": mapname, "seat": seat, "err": repr(e)[:200], "tb": tb, "out": out[-500:]}
    x = dd["rounds"][-1][seat]
    o = dd["rounds"][-1]["B" if seat == "A" else "A"]
    row = {"map": mapname, "seat": seat, "seed": seed, "res": [x["titanium_collected"], x["kinds"].get("harvester", 0),
                                                              x["titanium"]],
           "opp": [o["titanium_collected"], o["kinds"].get("harvester", 0), o["titanium"]],
           "winner": dd["result"].get("winner"), "wc": dd["result"].get("win_condition"),
           "turns": len(dd["rounds"]), "tb": tb, "tle": dd["result"].get("tle_turns")}
    if marks:
        row["marks"] = [ln for ov in decode.overlays(rep)["stdout"] for ln in ov[2].splitlines()
                        if ln.startswith(("race-alt", "race-drop", "race %s core" % mapname))][:6]
    if curve:
        row["curve"] = [[r[seat]["titanium_collected"], r[seat]["kinds"].get("harvester", 0), r[seat]["titanium"]]
                        for r in dd["rounds"]]
    if keep_replay:
        shutil.move(rep, keep_replay)
    else:
        os.remove(rep)
    return row


def evaluate(base, scr, mapname, core, seat_order, cores, tag, **kw):
    """Build a candidate bot with SEAT_ORDER for (MAP, CORE) and play it in its seat."""
    d = make_bot(base, os.path.join(scr, "c", tag), {mapname: {tuple(core): seat_order}})
    try:
        row = play(d, mapname, seat_of(core, cores), scr, **kw)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    row["cand"] = tag
    return row


def key(row):
    """Lexicographic r1000 tiebreak key (collected, harvesters, stored)."""
    if "res" not in row or row.get("tb"):
        return (-1, -1, -1)
    return tuple(row["res"])
