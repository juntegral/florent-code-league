"""Summarise one match log written by tools/match.sh (run with python3 -I).

Usage: python3 -I tools/scan_log.py OUTDIR [OUTDIR ...]   -> one JSON line per match on stdout.

Counts per team (A, B): overruns (M27OVR), host-caught exceptions (M27EXC), any other line that names an
Exception or Error (uncaught or engine-reported), forced burns (M27BURN) and forced exceptions
(M27EXPECTEXC) of the fixture, burns without a matching overrun and overruns without a matching burn,
the largest section cost seen and the smallest end-of-turn headroom.
"""
import json
import re
import sys
from pathlib import Path

ROBOT = re.compile(r"^\[(A|B): #(\d+)@(\d+)\] (.*)$")
WIN = re.compile(r"^\[server\]\s+(\S+) \((A|B)\) wins \(round (\d+)\)")
REASON = re.compile(r"^\[server\] Reason: (.*)$")
KV = re.compile(r"(\w+)=(-?\d+)")
EXC_WORD = re.compile(r"\b\w*(Exception|Error)\b")


def scan(outdir):
    d = Path(outdir)
    run = json.loads((d / "run.json").read_text())
    res = dict(run)
    res["dir"] = "/".join(d.parts[-3:])
    res.update(winner=None, win_round=None, reason=None, other_exc_lines=0)
    teams = {t: dict(ovr=0, exc=0, burn=0, expect_exc=0, unmatched_burn=0, unmatched_ovr=0,
                     sec_max={}, min_head=None, robots=0) for t in "AB"}
    burns = {t: set() for t in "AB"}
    ovrs = {t: set() for t in "AB"}
    robots = {t: set() for t in "AB"}
    for line in (d / "log.txt").read_text(errors="replace").splitlines():
        m = WIN.match(line)
        if m:
            res["winner"], res["win_round"] = m.group(2), int(m.group(3))
            continue
        m = REASON.match(line)
        if m:
            res["reason"] = m.group(1)
            continue
        m = ROBOT.match(line)
        if not m:
            if EXC_WORD.search(line):
                res["other_exc_lines"] += 1
            continue
        team, rid, msg = m.group(1), int(m.group(2)), m.group(4)
        t = teams[team]
        robots[team].add(rid)
        kv = dict((k, int(v)) for k, v in KV.findall(msg))
        if msg.startswith("M27OVR"):
            t["ovr"] += 1
            ovrs[team].add((rid, kv["start"]))
        elif msg.startswith("M27EXC"):
            t["exc"] += 1
        elif msg.startswith("M27BURN"):
            t["burn"] += 1
            burns[team].add((rid, kv["start"]))
        elif msg.startswith("M27EXPECTEXC"):
            t["expect_exc"] += 1
        elif msg.startswith("M27SEC"):
            name = msg.split()[1]
            t["sec_max"][name] = max(t["sec_max"].get(name, 0), kv["max"])
        elif msg.startswith("M27HEAD"):
            h = kv["left"]
            t["min_head"] = h if t["min_head"] is None else min(t["min_head"], h)
        elif EXC_WORD.search(msg):
            # Stack-trace headers and messages from robots that are not ours (or uncaught) land here.
            t.setdefault("exc_word_lines", 0)
            t["exc_word_lines"] += 1
    for team in "AB":
        teams[team]["unmatched_burn"] = len(burns[team] - ovrs[team])
        teams[team]["unmatched_ovr"] = len(ovrs[team] - burns[team])
        teams[team]["robots"] = len(robots[team])
    res["teams"] = teams
    return res


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(json.dumps(scan(arg), sort_keys=True))
