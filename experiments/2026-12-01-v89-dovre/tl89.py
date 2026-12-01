"""v89 timeline per decoded dovre game (copy of v87 tl87.py, diagonal halves): every STEP rounds, our/their Ti stock, collected, alive Ti harvesters (by ore),
builders, spikes; enemy buildings on our half; our placements in the window; who killed our harvesters/conveyors/builders.
  python3 -I tl87.py DEC.json OURSEAT [STEP=50] [END=1000]"""
import collections
import json
import sys

d = json.load(open(sys.argv[1]))
us = sys.argv[2]
th = "B" if us == "A" else "A"
STEP = int(sys.argv[3]) if len(sys.argv) > 3 else 50
END = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
rows = d["header"]["rows"]
W = d["header"]["width"]
ti = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "2"}
half = (lambda x, y: x + y < 29) if us == "A" else (lambda x, y: x + y > 29)   # dovre: diagonal halves
R = d["rounds"]
L = d["lifetimes"]


def alive(t, kind, r, where=None):
    return [e for e in L if e["team"] == t and e["kind"] == kind and e["born"] <= r and (e["died"] is None or e["died"] > r)
            and (where is None or where(e))]


fires = collections.defaultdict(list)
for e in d["events"]:
    if e[1] == "fire":
        fires[(e[0], e[6], e[7])].append((e[2], e[3], e[4], e[5]))
lastdmg = {}
for e in d["events"]:
    if e[1] == "damage" and e[3] == us:
        src = fires.get((e[0], e[5], e[6]))
        lastdmg[e[2]] = (e[0], src[0] if src else ("?",))
nR = len(R) - 1
for r0 in list(range(0, min(END, nR), STEP)) + [nR]:
    r1 = min(r0 + STEP, nR)
    s = R[min(r0, nR)]
    hu = alive(us, "harvester", r0, lambda e: (e["x"], e["y"]) in ti)
    ht = alive(th, "harvester", r0, lambda e: (e["x"], e["y"]) in ti)
    esp = alive(th, "spike", r0, lambda e: half(e["x"], e["y"]))
    pl = collections.Counter(e[4] for e in d["events"] if e[1] == "place" and e[3] == us and r0 < e[0] <= r1)
    dead = collections.Counter()
    for e in L:
        if e["team"] == us and e["died"] is not None and r0 < e["died"] <= r1 and e["kind"] in ("harvester", "conveyor", "builder_bot"):
            k = lastdmg.get(e["id"], (0, ("?",)))[1]
            dead["%s<%s" % (e["kind"][:4], k[1] if len(k) > 1 else k[0])] += 1
    print("r%4d stock %4d/%4d col %5d/%5d Tih %d/%d [%s] bld %d/%d spk %d/%d esp_ourhalf %d | place %s | dead %s" % (
        r0, s[us]["titanium"], s[th]["titanium"], s[us]["titanium_collected"], s[th]["titanium_collected"], len(hu), len(ht),
        " ".join("%d,%d" % (e["x"], e["y"]) for e in hu), s[us]["kinds"].get("builder_bot", 0), s[th]["kinds"].get("builder_bot", 0),
        s[us]["kinds"].get("spike", 0), s[th]["kinds"].get("spike", 0), len(esp), dict(pl), dict(dead)))
