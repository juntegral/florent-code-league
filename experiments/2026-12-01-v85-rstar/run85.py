#!/usr/bin/env python3
"""v85 runner (from experiments/2026-11-30-v74-enddump/rungames.py): JOBS lines `<map> <seed> <seat> <bot> <opp>`; our
bot plays seat A or B, opp is a folder under UP (rusht, cutt, v75) or a puppet folder path (the gauntlet's
SCRATCH/pup/<cell>). One JSON line per game: win (us/them), turns, cond, Ti collected r100 / r200 / end for both sides,
our tracebacks and tle turns, our v85 marks (rstar-hold per kind, rstar-cls changes).
  PAR=4 python3 -I run85.py UP SCR JOBS > res.jsonl"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"


def summ(rep, us):
    th = "B" if us == "A" else "A"
    d = decode.decode(rep)
    R = d["rounds"]
    o = {"ti200": [R[min(200, len(R) - 1)][x]["titanium_collected"] for x in (us, th)],
         "ti100": [R[min(100, len(R) - 1)][x]["titanium_collected"] for x in (us, th)]}
    hold = {}
    cls = []
    tb = tle = 0
    for e in d["events"]:
        if e[1] == "tle" and e[3] == us:
            tle += 1
        if e[1] in ("stdout", "stdout_error") and e[3] == us:
            if "Traceback" in e[5]:
                tb += 1
            for ln in e[5].splitlines():
                if ln.startswith("rstar-hold "):
                    k = ln.split()[1]
                    hold[k] = hold.get(k, 0) + 1
                elif ln.startswith("rstar-cls "):
                    cls.append("r%d:%s" % (e[0], ln.split()[3]))
    o.update({"hold": hold, "cls_n": len(cls), "cls": cls[:6], "tb": tb, "tle": tle})
    return o


def one(j, up, scr):
    m, seed, us, bot, opp = j
    od = opp if os.path.isabs(opp) else os.path.join(up, opp)
    on = os.path.basename(od.rstrip("/"))
    a, b = (os.path.join(up, bot), od) if us == "A" else (od, os.path.join(up, bot))
    tag = "%s_%s_s%s_%s_%s" % (m, us, seed, bot, on)
    rep = os.path.join(scr, tag + ".replay26")
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", seed, "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=3600)
    try:
        res = json.loads(p.stdout)
    except ValueError:
        return {"tag": tag, "exit": p.returncode, "out": (p.stdout + p.stderr)[-300:]}
    th = "B" if us == "A" else "A"
    w = res.get("winner")
    g = {"tag": tag, "map": m, "seed": int(seed), "us": us, "bot": bot, "opp": on,
         "win": "us" if w == us else "them" if w == th else None, "turns": res.get("turns"),
         "cond": res.get("win_condition"), "ti": [res.get("%s_titanium_collected" % x.lower()) for x in (us, th)]}
    try:
        g.update(summ(rep, us))
    except Exception as ex:  # noqa: BLE001
        g["decode_err"] = str(ex)[:80]
    g["tb"] = g.get("tb", 0) + sum(1 for x in p.stderr.splitlines() if "Traceback" in x)
    return g


if __name__ == "__main__":
    up, scr, jf = sys.argv[1:4]
    os.makedirs(scr, exist_ok=True)
    jobs = [l.split() for l in open(jf) if l.strip() and not l.startswith("#")]
    with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
        for g in ex.map(lambda j: one(j, up, scr), jobs):
            print(json.dumps(g), flush=True)
