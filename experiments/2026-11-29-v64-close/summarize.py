#!/usr/bin/env python3
"""v64 summary: per game of RES (run.py JSON lines) with its replay in REP, our side's result plus the switch signature:
our choke mines laid (round, tile), mines that went off (round, tile), the proxy's sentinels (round, tile, death round),
first core damage to us. `us` = the folder that is not a proxy (px/...) / the first arm folder given.
  python3 -I summarize.py RES REP [ARM_PREFIX...]"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

decode.STDOUT_CAP = 10 ** 7
res, rep = sys.argv[1], sys.argv[2]
prefixes = sys.argv[3:] or ["base", "m"]
for line in open(res):
    o = json.loads(line)
    if "winner" not in o or "cond" not in o:
        print("FAIL", o)
        continue
    a_us = any(o["A"].startswith(p) for p in prefixes) and not o["A"].startswith("px")
    us, th = ("A", "B") if a_us else ("B", "A")
    tag = "%s_s%s_%s_%s" % (o["map"], o["seed"], o["A"].replace("/", "-"), o["B"].replace("/", "-"))
    d = decode.decode(os.path.join(rep, tag + ".replay26"))
    mines, boom, sents = [], [], {}
    for e in d["events"]:
        if e[1] == "place" and e[3] == us and e[4] == "mine" and e[0] <= 200:
            mines.append("r%d(%d,%d)" % (e[0], e[5], e[6]))
        elif e[1] == "mine":
            boom.append("r%d(%d,%d)" % (e[0], e[4], e[5]))
        elif e[1] == "place" and e[3] == th and e[4] == "sentinel" and e[0] <= 300:
            sents[e[2]] = ["r%d(%d,%d)" % (e[0], e[5], e[6]), None]
        elif e[1] == "remove" and e[2] in sents:
            sents[e[2]][1] = e[0]
    arm = (o["A"] if a_us else o["B"]).split("/")[0]
    opp = (o["B"] if a_us else o["A"]).split("/")[-1]
    print("%-5s %-8s s%s us=%s vs %-14s %s %-4s r%-4d ti %5s/%-5s dmg1 %-4s err %d/%d tle %d/%d | mines %s | boom %s | sen %s" % (
        arm, o["map"], o["seed"], us, opp, "W" if o["winner"] == us else "L", o["cond"][:4], o["rounds"], o["ti_" + us],
        o["ti_" + th], o["dmg1"][us], o["err"][us], o["err"][th], o["tle"][us], o["tle"][th], " ".join(mines[:6]),
        " ".join(boom[:5]), " ".join("%s-%s" % (v[0], v[1]) for v in list(sents.values())[:4])))
