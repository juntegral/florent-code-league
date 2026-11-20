#!/usr/bin/env python3
"""The gate.reserve boundary case of verdict.md 2.4 (Big O heimaey, match 04c00b6d, game 6, our seat A, departure r42), read
from the replay: per round r30-r50 our store head (phase, cls, responder) and squad word (alert tile, squad mask); builder
reports in slots 12/13 on change (R_THREAT = 6 with its status = stamp low 3 bits, bots/v10/builder.py send_report);
builder number -> id (slots 2/3); heals and enemy attacks on the alert tiles (10,3) and (5,5); our builders' positions.
  python3 -I experiments/2026-11-21-v10-server/borderline.py > borderline.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
import scene  # noqa: E402
import scene_server  # noqa: E402

g = next(x for x in scene_server.games() if x["gid"] == "04c00b6d-3f2c-4bb9-a657-5a2cb68c031c_6")
path = rr.open_game(g)
us = g["us"]
rp = rr.decode.read_replay(path)
D = rr.decode.decode(path, with_entities=True)
st = scene.store_series(rp, us)
num = {}
for c in st:
    if c[2]:
        num[c[2]] = c[3] & 63
life = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] == "builder_bot"]


def pos(lf, r):
    x, y = lf["x"], lf["y"]
    for pr, px, py in lf.get("path", []):
        if pr > r:
            break
        x, y = px, py
    return x, y


print("builder id -> number: %s" % {lf["id"]: num.get(lf["id"] & 0xFFFFFFFF) for lf in life})
last = {12: None, 13: None}
T = ((10, 3), (5, 5))
for r in range(30, 51):
    h, q = st[r][0], st[r][11]
    al = ((q >> 19) & 63, (q >> 25) & 63) if (q >> 31) & 1 else None
    line = "r%d phase %d cls %d responder %d alert %s squad %s" % (r, (h >> 18) & 7, (h >> 27) & 3, (h >> 29) & 7, al,
                                                                    [i for i in range(7) if (q & 127) >> i & 1])
    for sl in (12, 13):
        v = st[r][sl]
        if v != last[sl] and (v >> 12) & 15 == 6:
            line += " | report #%d R_THREAT (%d,%d) status %d" % ((v >> 16) & 63, v & 63, (v >> 6) & 63, (v >> 22) & 7)
        last[sl] = v
    for e in D["events"]:
        if e[0] == r and e[1] in ("heal", "attack") and (e[6], e[7]) in T:
            line += " | %s %s by %s#%s at (%d,%d) on (%d,%d)" % ("us" if e[3] == us else "them", e[1], e[2],
                                                               num.get(e[2] & 0xFFFFFFFF, "?"), e[4], e[5], e[6], e[7])
    line += " | ours " + " ".join("#%s@%s" % (num.get(lf["id"] & 0xFFFFFFFF, "?"), pos(lf, r)) for lf in life
                                  if lf["born"] <= r and (lf["died"] is None or lf["died"] > r))
    print(line)
