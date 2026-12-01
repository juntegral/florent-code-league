#!/usr/bin/env python3
"""v105: play race seats against an idle bot, ONE game at a time (6 other agents share the 4 cores), and print the end
tuple of our seat (titanium_collected, harvesters, titanium stored at the last round) per game; the replay is decoded
and deleted at once. A job is MAP SEAT [SEATJSON]: SEATJSON (audit.py --seat output) replaces our seat's order in a copy
of BOT (race_sched.SCHEDS[map][core] = that seat, appended to the copy's race_sched.py).
  python3 -I play.py BOT SCR OUT.jsonl MAP:SEAT[:SEATJSON] ...   (seed 1, --tle 10)"""
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

AT = (10, 14, 40, 70, 100, 500)
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"
HOOK = ("\n\n# v105 audit hook (scratch copy only): one seat's order replaced\nimport json as _j\n"
        "_a = _j.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'v105_seat.json')))\n"
        "_s = _a['seat']\n_s['spawns'] = [tuple(x) for x in _s['spawns']]\n"
        "_s['ops'] = {int(k): [tuple(o) for o in v] for k, v in _s['ops'].items()}\n"
        "SCHEDS.setdefault(_a['map'], {})[tuple(_a['core'])] = _s\n")


def play(bot, scr, m, seat, sj=None, seed=1):
    d = bot
    if sj:
        a = json.load(open(sj))
        d = os.path.join(scr, "c_" + os.path.basename(sj)[:-5])
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(bot, d)
        json.dump({"map": m, "core": a["core"], "seat": a["seat"]}, open(os.path.join(d, "v105_seat.json"), "w"))
        open(os.path.join(d, "race_sched.py"), "a").write(HOOK)
    idle = os.path.join(scr, "idle")
    os.makedirs(idle, exist_ok=True)
    open(os.path.join(idle, "main.py"), "w").write(IDLE)
    rep = os.path.join(scr, "v105_%s_%s_%d.replay26" % (m, seat, os.getpid()))
    a, b = (d, idle) if seat == "A" else (idle, d)
    t = time.time()
    p = subprocess.run([FCODE, "run", a, b, os.path.join(ROOT, "maps", m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    tb = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
    dd = decode.decode(rep)
    os.remove(rep)
    x = dd["rounds"][-1][seat]
    at = {r: [dd["rounds"][r][seat]["titanium_collected"], dd["rounds"][r][seat]["kinds"].get("harvester", 0),
              dd["rounds"][r][seat]["titanium"]] for r in AT if r < len(dd["rounds"])}
    marks = [e[5] for e in dd["events"] if e[1] == "stdout" and e[3] == seat and "race" in e[5]][:3]
    return {"map": m, "seat": seat, "seat_json": sj and os.path.basename(sj), "res": [x["titanium_collected"],
            x["kinds"].get("harvester", 0), x["titanium"]], "rounds": len(dd["rounds"]), "tb": tb,
            "tle": dd["result"]["tle_turns"], "max_us": dd["result"]["max_exec_us"], "sec": round(time.time() - t),
            "marks": marks, "at": at}


def main():
    bot, scr, outp = sys.argv[1:4]
    for job in sys.argv[4:]:
        parts = job.split(":")
        r = play(bot, scr, parts[0], parts[1], parts[2] if len(parts) > 2 else None)
        print(json.dumps(r), flush=True)
        with open(outp, "a") as fo:
            fo.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
