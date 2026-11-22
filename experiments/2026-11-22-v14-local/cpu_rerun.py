#!/usr/bin/env python3
"""Solo reruns, one game at a time, of the v14 seats over 5 ms: (1) the one cpu_solo seat (siege_drain vs
bots/v14/c_report.py on dovre, seed 1, seat B: the core at r470), three runs of arm A (c_report.py) and three of the base
(c_report_base.py = v13 SHIP3); (2) the one timed-out turn of the scene grid (spike_mine vs bots/v14/c_log_armC.py on
dovre, seed 1, seat B, 20806 us with two games at a time), three runs of arm C without the log (c_report_armC.py), two
with it (c_log_armC.py) and two of the base (c_report_base.py). Per run: the seat's max unit-turn time and where, turns
>= 5 ms, timed-out turns, and the top three core turns (cpu_solo.per_turn and the replay's bot_output).
  python3 -I experiments/2026-11-22-v14-local/cpu_rerun.py > experiments/2026-11-22-v14-local/cpu_rerun.txt"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import cpu_solo  # noqa: E402
import decode  # noqa: E402


def core_top(path, team):
    rp = decode.read_replay(path)
    D = decode.decode(path)
    cid = [c["id"] for c in D["header"]["cores"] if c["team"] == team][0]
    v = []
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo and bo.get("id") == cid:
                v.append((bo.get("exec_time_us", 0), r))
    v.sort(reverse=True)
    return v[:3]


with tempfile.TemporaryDirectory() as tmp:
    for opp, b, n in (("bots/_probe/siege_drain.py", "bots/v14/c_report.py", 3),
                      ("bots/_probe/siege_drain.py", "bots/v14/c_report_base.py", 3),
                      ("bots/_probe/spike_mine.py", "bots/v14/c_report_armC.py", 3),
                      ("bots/_probe/spike_mine.py", "bots/v14/c_log_armC.py", 2),
                      ("bots/_probe/spike_mine.py", "bots/v14/c_report_base.py", 2)):
        for k in range(n):
            rp = os.path.join(tmp, "r.replay26")
            cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", opp, b, "maps/dovre.map26",
                   "--seed", "1", "--tle", "10", "--json", "--mark", "0", "--replay", rp]
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            print("$ .venv/bin/fcode " + " ".join(cmd[2:-1]) + " <tmp>  (run alone, try %d)" % (k + 1))
            if p.returncode != 0:
                print("EXIT %d" % p.returncode)
                continue
            o = cpu_solo.per_turn(rp)["B"]
            print("  B %-26s max_us %5d at %s | turns >= 5 ms %d | tle %d | core top turns (us, round) %s" % (
                b, o["max"], o["at"], o["slow5"], o["tle"], core_top(rp, "B")))
            sys.stdout.flush()
