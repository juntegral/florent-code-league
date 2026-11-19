"""Idle-detection check: v1 in seat A and seat B against the starter bot, one game per (map, seat), seed 2000.
Maps: maps/dev/* (29) + pool 'select' and 'confirm' maps (10). The 'score' maps are never read or run.
Flags a game when the v1 side collected 0 titanium, built < 3 buildings, or had an exception / interrupted turn / turn > 10 ms.
'before' = commit BEFORE_COMMIT exported with git archive; 'after' = working tree bots/v1.
Run from the repo root:  python3 -I experiments/2026-11-19-v1fix/idle_check.py [after|before|both]"""
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-19-v1"))
os.environ.setdefault("FLORENT_SCRATCH", os.path.join(tempfile.gettempdir(), "florent-scratch"))
import _lib  # noqa: E402

BEFORE_COMMIT = "a15ada2"
SEED = 2000
STARTER = os.path.join(ROOT, "bots", "starter")
split = json.load(open(os.path.join(ROOT, "harness", "pool_split.json")))["split"]
maps = ["dev/" + os.path.basename(p)[:-len(".map26")] for p in sorted(glob.glob(os.path.join(ROOT, "maps", "dev", "*.map26")))]
maps += list(split["select"]) + list(split["confirm"])  # 'score' is deliberately absent


def bot_entry(which):
    if which == "after":
        return os.path.join(ROOT, "bots", "v1", "c_report.py")
    d = os.path.join(_lib.SCRATCH, "v1-before")
    if not os.path.isdir(os.path.join(d, "bots", "v1")):
        os.makedirs(d, exist_ok=True)
        subprocess.run("git archive %s bots/v1 | tar -x -C %s" % (BEFORE_COMMIT, d), shell=True, cwd=ROOT, check=True)
    return os.path.join(d, "bots", "v1", "c_report.py")


def run(which):
    entry = bot_entry(which)
    jobs = []
    for mp in maps:
        for seat in ("A", "B"):
            a, b = (entry, STARTER) if seat == "A" else (STARTER, entry)
            jobs.append(dict(a=a, b=b, mp=mp, seed=SEED))
    res = _lib.run_many(jobs, procs=4)
    rows = []
    for j, r in zip(jobs, res):
        seat = "A" if j["a"] == entry else "B"
        s = r["result"] or {}
        mine = seat.lower()
        ti = s.get(mine + "_titanium_collected")
        bl = s.get(mine + "_buildings")
        v1 = (r.get("v1") or {})
        errs = sum(v["errors"] for k, v in v1.items() if k.startswith(seat + ":"))
        o10 = sum(v["over10"] for k, v in v1.items() if k.startswith(seat + ":"))
        intr = sum(v["interrupted"] for k, v in v1.items() if k.startswith(seat + ":"))
        why = []
        if ti is None or ti == 0:
            why.append("ti=0")
        if bl is None or bl < 3:
            why.append("bld<3")
        if errs or r["tracebacks"] or r["exit"] != 0:
            why.append("exc")
        if o10 or intr:
            why.append("tle")
        rows.append((j["mp"], seat, ti, bl, errs, o10 + intr, s.get("winner"), why))
    return rows


def table(which, rows):
    out = ["== %s (v1 vs starter, seed %d) ==" % (which, SEED), "%-22s %-4s %8s %6s %5s %5s %-6s %s" % ("map", "seat", "ti_coll", "bld", "exc", "tle", "winner", "flag")]
    bad = 0
    for mp, seat, ti, bl, e, t, w, why in rows:
        bad += 1 if why else 0
        out.append("%-22s %-4s %8s %6s %5s %5s %-6s %s" % (mp, seat, ti, bl, e, t, w, ",".join(why) or "-"))
    out.append("flagged games: %d of %d" % (bad, len(rows)))
    for mp, seat, ti, bl, e, t, w, why in rows:
        if why:
            out.append("  FLAG %s seat %s: %s" % (mp, seat, ",".join(why)))
    return "\n".join(out)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    for w in (["before", "after"] if which == "both" else [which]):
        print(table(w, run(w)), flush=True)
