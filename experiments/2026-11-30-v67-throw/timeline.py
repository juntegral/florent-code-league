"""Timeline of one game. usage: tl.py GIDPREFIX US [R_END] [STEP]"""
import glob
import os
import sys

sys.path.insert(0, "/home/user/florent-code-league/.claude/worktrees/agent-a21c348a1eff4e60c/tools/replay")
import decode  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode_throws import DIRS, side  # noqa

pre, us = sys.argv[1], sys.argv[2]
rend = int(sys.argv[3]) if len(sys.argv) > 3 else 160
step = int(sys.argv[4]) if len(sys.argv) > 4 else 10
p = None
DIRS = DIRS + ["/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v67/rep"]
for d in DIRS:
    g = glob.glob(d + "/" + pre + "*.replay26")
    if g:
        p = g[0]
        break
d = decode.decode(p, with_entities=True)
h = d["header"]
them = "B" if us == "A" else "A"
life = {l["id"]: l for l in d["lifetimes"]}
pos = {}  # builder id -> pos per round
ev_by_r = {}
for e in d["events"]:
    ev_by_r.setdefault(e[0], []).append(e)
# reconstruct builder positions per round
bpos = {}
for l in d["lifetimes"]:
    if l["kind"] == "builder_bot":
        bpos[l["id"]] = [(l["born"], l["x"], l["y"])] + [tuple(x) for x in l.get("path", [])]


def where(i, r):
    pth = bpos[i]
    cur = None
    for rr, x, y in pth:
        if rr <= r:
            cur = (x, y)
    return cur


print(p.split("/")[-1], "us", us, "core", h["cores"], "pit", h["pit"])
for r0 in range(0, rend, step):
    R = d["rounds"][min(r0 + step - 1, len(d["rounds"]) - 1)]
    k = R[us]["kinds"]
    ko = R[them]["kinds"]
    enemy_here = []
    for i, l in life.items():
        if l["kind"] == "builder_bot" and l["team"] == them and l["born"] <= r0 + step - 1 and (l["died"] is None or l["died"] > r0 + step - 1):
            w = where(i, r0 + step - 1)
            if w and side(h, *w) == us:
                enemy_here.append(w)
    mine_here = []
    for i, l in life.items():
        if l["kind"] == "builder_bot" and l["team"] == us and l["born"] <= r0 + step - 1 and (l["died"] is None or l["died"] > r0 + step - 1):
            w = where(i, r0 + step - 1)
            if w and side(h, *w) == them:
                mine_here.append(w)
    lost, built, obuilt, att = [], [], [], 0
    for r in range(r0, r0 + step):
        for e in ev_by_r.get(r, []):
            if e[1] == "remove" and e[3] == us and e[4] != "builder_bot":
                lost.append(e[4][:3] + "%d,%d" % (e[5], e[6]))
            if e[1] == "remove" and e[3] == us and e[4] == "builder_bot":
                lost.append("BOT%d,%d" % (e[5], e[6]))
            if e[1] == "remove" and e[3] == them and e[4] == "builder_bot":
                lost.append("xEN%d,%d" % (e[5], e[6]))
            if e[1] == "place" and e[3] == us and e[4] not in ("builder_bot",):
                built.append(e[4][:3] + "%d,%d" % (e[5], e[6]))
            if e[1] == "place" and e[3] == them and e[4] not in ("builder_bot", "conveyor", "harvester") :
                obuilt.append(e[4][:3] + "%d,%d" % (e[5], e[6]))
            if e[1] == "attack" and e[3] == them:
                att += 1
    print("r%3d-%3d Ti %4d/%4d col %4d/%4d | us h%d c%d b%d L%d | op h%d c%d b%d L%d | en@us %s | us@en %s | att %d" % (
        r0, r0 + step - 1, R[us]["titanium"], R[them]["titanium"], R[us]["titanium_collected"], R[them]["titanium_collected"],
        k.get("harvester", 0), k.get("conveyor", 0), k.get("builder_bot", 0), k.get("launcher", 0),
        ko.get("harvester", 0), ko.get("conveyor", 0), ko.get("builder_bot", 0), ko.get("launcher", 0), enemy_here, mine_here, att))
    if built:
        print("     usbuilt", " ".join(built))
    if obuilt:
        print("     opbuilt", " ".join(obuilt))
    if lost:
        print("     lost", " ".join(lost))
