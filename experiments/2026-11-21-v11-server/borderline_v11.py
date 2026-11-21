#!/usr/bin/env python3
"""The two loose-only gate.reserve2 cases of switch_scenes.txt (v11, Lorem Ipsum fano r60 #0 and Lorem Ipsum heimaey r45 #2),
read round by round as experiments/2026-11-21-v10-server/borderline.py did: head (phase, cls, responder), squad word (alert
tile, squad mask), R_THREAT reports (status), heals / attacks / removals on the alert tiles, our builders' positions.
  python3 -I experiments/2026-11-21-v11-server/borderline_v11.py > borderline_v11.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import games_v11  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-local"))
import rr  # noqa: E402
import scene  # noqa: E402

CASES = (("b12ac9a4-79e7-4da3-a7ef-4904eceb7c12_2", 60, ((3, 8), (6, 1))),
         ("b12ac9a4-79e7-4da3-a7ef-4904eceb7c12_6", 45, ((3, 7),)))
G = {g["gid"]: g for g in games_v11.games()}
for gid, r0, T in CASES:
    g = G[gid]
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
    print("==== %s %s %s seat %s, departure r%d, tiles %s" % (g["opponent"], g["map"], gid[:8], us, r0, T))
    last = {12: None, 13: None}
    for r in range(max(0, r0 - 30), r0 + 8):
        h, q = st[r][0], st[r][11]
        al = ((q >> 19) & 63, (q >> 25) & 63) if (q >> 31) & 1 else None
        line = "r%d phase %d cls %d responder %d alert %s squad %s" % (r, (h >> 18) & 7, (h >> 27) & 3, (h >> 29) & 7, al,
                                                                        [i for i in range(7) if (q & 127) >> i & 1])
        for sl in (12, 13):
            v = st[r][sl]
            if v != last[sl] and (v >> 31) & 1 and (v >> 12) & 15 == 6:
                line += " | report #%d R_THREAT (%d,%d) status %d" % ((v >> 16) & 63, v & 63, (v >> 6) & 63, (v >> 22) & 7)
            last[sl] = v
        for e in D["events"]:
            if e[0] == r and e[1] in ("heal", "attack") and (e[6], e[7]) in T:
                line += " | %s %s by #%s at (%d,%d) on (%d,%d)" % ("us" if e[3] == us else "them", e[1],
                                                                 num.get(e[2] & 0xFFFFFFFF, "?"), e[4], e[5], e[6], e[7])
            if e[0] == r and e[1] in ("remove", "place") and (e[5], e[6]) in T:
                line += " | %s %s %s on (%d,%d)" % (e[1], e[3], e[4], e[5], e[6])
        line += " | ours " + " ".join("#%s@%s" % (num.get(lf["id"] & 0xFFFFFFFF, "?"), pos(lf, r)) for lf in life
                                      if lf["born"] <= r and (lf["died"] is None or lf["died"] > r))
        print(line)
