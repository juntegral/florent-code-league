#!/usr/bin/env python3
"""Counts across the four S2 games from games/G*/read.txt (written by read_s2.py; run that first).
Spikes per team: total; home (d_own <= 3); on the enemy side (d_enemy < d_own); touching a connected enemy line tile at
placement ([conn] >= 1); of those, placed before round 30 / 60. Mines per team: total; own side (d_own < d_enemy);
next to an own line tile (N8 >= 1); triggered (and the victim team). Builder deaths by cause.
Usage: python3 -I experiments/scout/2026-11-22-S2/tally_s2.py"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SP = re.compile(r"^    r\s*(\d+) (\w+) \(\s*(\d+),\s*(\d+)\) d_own\s+(\d+) d_enemy\s+(\d+)\s+enemy_line (\d+) \[conn (\d+)\]")
MN = re.compile(r"^    r\s*(\d+) (\w+) \(\s*(\d+),\s*(\d+)\) d_own\s+(\d+) d_enemy\s+(\d+)\s+own_line N4 (\d+) N8 (\d+)"
                r".*?(TRIGGERED r\d+ victim (\w+)|removed|alive)")
DE = re.compile(r"^  (\w+) builder deaths by cause: (.*) \(builders spawned (\d+)\)")
WIN = re.compile(r"^result: winner \w \((\w+)\) by (\w+) after (\d+)")


def main():
    for g in ("G1", "G2", "G3", "G4"):
        p = os.path.join(HERE, "games", g, "read.txt")
        lines = open(p).read().splitlines()
        sec = None
        sp, mn = {}, {}
        win = None
        deaths = []
        for ln in lines:
            m = WIN.match(ln)
            if m:
                win = m.groups()
            if ln.startswith("== "):
                sec = ln[3:12]
            m = SP.match(ln)
            if m and sec.startswith("spikes"):
                r, t, x, y, do, de, el, ec = m.groups()
                s = sp.setdefault(t, {"n": 0, "home<=3": 0, "enemy_side": 0, "on_conn_enemy_line": 0, "on_line_r<30": 0,
                                      "on_line_r<60": 0, "first_on_line": None})
                s["n"] += 1
                s["home<=3"] += int(do) <= 3
                s["enemy_side"] += int(de) < int(do)
                if int(ec) >= 1:
                    s["on_conn_enemy_line"] += 1
                    s["on_line_r<30"] += int(r) < 30
                    s["on_line_r<60"] += int(r) < 60
                    s["first_on_line"] = int(r) if s["first_on_line"] is None else min(s["first_on_line"], int(r))
            m = MN.match(ln)
            if m and sec.startswith("mines"):
                r, t, x, y, do, de, n4, n8, fate, vic = m.groups()
                s = mn.setdefault(t, {"n": 0, "own_side": 0, "next_to_own_line": 0, "triggered": 0, "victims": {}})
                s["n"] += 1
                s["own_side"] += int(do) < int(de)
                s["next_to_own_line"] += int(n8) >= 1
                if fate.startswith("TRIGGERED"):
                    s["triggered"] += 1
                    s["victims"][vic] = s["victims"].get(vic, 0) + 1
            m = DE.match(ln)
            if m:
                deaths.append(m.groups())
        print("%s winner %s by %s at %s" % (g, win[0], win[1], win[2]))
        for t in sorted(sp):
            print("  spikes %-3s %s" % (t, sp[t]))
        for t in sorted(mn):
            print("  mines  %-3s %s" % (t, mn[t]))
        for t, d, n in deaths:
            print("  deaths %-3s %s of %s spawned" % (t, d, n))


if __name__ == "__main__":
    main()
