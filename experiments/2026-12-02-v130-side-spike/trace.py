#!/usr/bin/env python3
"""Round-by-round trace of one posted episode (docs/build-v130-side-spike-2026-12-02.md 1.4): the enemy builders within
Chebyshev 2 of the enemy spike S (tile, hp), S's hp, my spikes within Chebyshev 1 of S or of those builders (tile, hp), heals.
  python3 -I trace.py REPLAY OUR_SEAT SX SY R0 R1"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

rep, seat, sx, sy, r0, r1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
en = "B" if seat == "A" else "A"
d = D.decode(rep, with_entities=True)
life = {l["id"]: l for l in d["lifetimes"]}
hp = {}
pos = {}
for l in d["lifetimes"]:
    hp[l["id"]] = l["hp0"]
    pos[l["id"]] = (l["x"], l["y"])
alive = set()
ev = sorted(d["events"], key=lambda e: e[0])
paths = {l["id"]: [tuple(p) for p in l.get("path", [])] for l in d["lifetimes"] if l["kind"] == "builder_bot"}
k = 0
S = (sx, sy)


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


for r in range(0, r1 + 1):
    heals = []
    fires = []
    while k < len(ev) and ev[k][0] == r:
        e = ev[k]
        k += 1
        if e[1] == "place":
            alive.add(e[2])
            hp[e[2]] = e[7]
        elif e[1] == "remove":
            alive.discard(e[2])
        elif e[1] == "damage":
            hp[e[2]] = e[8]
        elif e[1] == "heal" and ch((e[6], e[7]), S) <= 2:
            heals.append("%s(%d,%d)->(%d,%d)" % (e[3], e[4], e[5], e[6], e[7]))
        elif e[1] == "fire" and e[3] == "spike" and ch((e[4], e[5]), S) <= 2:
            fires.append("%s(%d,%d)" % (e[2], e[4], e[5]))
    for i, p in paths.items():
        for q in p:
            if q[0] == r:
                pos[i] = (q[1], q[2])
    for i in list(alive):
        if life[i]["kind"] == "builder_bot" and life[i]["died"] is not None and life[i]["died"] <= r:
            alive.discard(i)
    if r < r0:
        continue
    eb = [(pos[i], hp[i]) for i in alive if life[i]["team"] == en and life[i]["kind"] == "builder_bot" and ch(pos[i], S) <= 2]
    mb = [(pos[i], hp[i]) for i in alive if life[i]["team"] == seat and life[i]["kind"] == "builder_bot" and ch(pos[i], S) <= 3]
    sh = [hp[i] for i in alive if life[i]["kind"] == "spike" and pos[i] == S]
    ms = [(pos[i], hp[i]) for i in alive if life[i]["team"] == seat and life[i]["kind"] == "spike" and
          (ch(pos[i], S) <= 1 or any(ch(pos[i], b[0]) <= 1 for b in eb))]
    print("r%d S=%s enemyB=%s ourSpikes=%s ourB=%s heals=%s fire=%s" % (r, sh, eb, ms, mb, heals, fires))
