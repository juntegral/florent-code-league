#!/usr/bin/env python3
"""v102 gate: tools/gate.py with more numbers per game, read from the decoded replay before it is deleted:
us_ti200 / op_ti200 (titanium_collected at round 200) and us_mines (mines we placed). Same arguments as tools/gate.py.
  python3 -I experiments/2026-12-01-v102-mine-cuts/g102.py --us base=DIR --us var=DIR --opp ... --cells m:s --seeds 1-6"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import gate  # noqa: E402
import decode  # noqa: E402


def play(job, scratch):
    us, usdir, opp, oppdir, m, seat, seed = job
    a, b = (usdir, oppdir) if seat == "A" else (oppdir, usdir)
    rep = os.path.join(scratch, "%s_%s_%s_%s_%d.replay26" % (us, opp, m, seat, seed))
    p = subprocess.run([gate.FCODE, "run", a, b, os.path.join(gate.MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    d = {"us": us, "opp": opp, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except Exception:
        d.update({"fail": True, "exit": p.returncode, "out": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    me = seat.lower()
    d.update({"us_w": res.get("winner") == seat, "winner": res.get("winner"), "cond": res.get("win_condition"),
              "turns": res.get("turns"), "us_ti": res.get(me + "_titanium_collected"),
              "op_ti": res.get(o.lower() + "_titanium_collected"), "us_st": res.get(me + "_titanium"),
              "tb": p.stderr.count("Traceback"), "archerr": p.stderr.count("ARCHERR")})
    tle = {"A": 0, "B": 0}
    try:
        out = decode.decode(rep, with_entities=False)
        for e in out["events"]:
            if e[1] == "tle":
                tle[e[3]] = tle.get(e[3], 0) + 1
            elif e[1] in ("stdout", "stdout_error") and "Traceback" in e[5]:
                d["tb"] += 1
        rr = out["rounds"]
        row = rr[min(199, len(rr) - 1)]
        d["us_ti200"] = row[seat]["titanium_collected"]
        d["op_ti200"] = row[o]["titanium_collected"]
        d["us_mines"] = sum(1 for e in out["events"] if e[1] == "place" and e[3] == seat and e[4] == "mine")
    except Exception as ex:
        d["decode"] = str(ex)[:60]
    d["tle_us"], d["tle_op"] = tle.get(seat, 0), tle.get(o, 0)
    try:
        os.remove(rep)
    except OSError:
        pass
    return d


gate.play = play
if __name__ == "__main__":
    gate.main()
