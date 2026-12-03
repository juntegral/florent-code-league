"""Core-kill losses: at the first enemy sentinel aimed at our core, our ammo / voltium / Ti, and whether a counter-sentinel
(HIT.sentinel mark) followed. Question (2026-12-04): v75 kills 69% of sentinels aimed at its core (own turrets in 49%), we
kill 36% (6%); is our counter-sentinel short of ammo or of titanium?
  python3 -I counter_when.py DIR   (local run_set output with .r26 + .json)"""
import sys, glob, os, collections, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/replay"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../2026-12-03-v16"))
from render import Game
from decode import overlays
from sentinel_answer import hits
def med(v):
    v = sorted(v); return v[len(v)//2] if v else -1
c = collections.Counter(); amm = []; volt = []; tis = []
files = sorted(glob.glob(os.path.join(sys.argv[1], "*.r26")))
for p in files:
    j = json.load(open(p[:-4] + ".json"))
    us = "A" if "_A_" in os.path.basename(p) else "B"
    if j["winner"] == us or j["win_condition"] != "core_destroyed":
        continue
    g = Game(p); R = g.d["rounds"]; th = "B" if us == "A" else "A"
    cx, cy = next(tuple(k["pos"]) for k in g.d["header"]["cores"] if k["team"] == us)
    first = next((e for e in g.d["events"] if e[1] == "place" and e[3] == th and e[4] == "sentinel" and hits(e[5], e[6], cx, cy)), None)
    if first is None:
        c["no core sentinel"] += 1; continue
    r0 = first[0]; s = R[r0][us]
    amm.append(s.get("ammo", 0)); volt.append(s.get("voltium_collected", 0)); tis.append(s.get("titanium", 0))
    o = overlays(p)["stdout"]
    hs = [x for x in o if "HIT.sentinel" in x[2] and x[0] >= r0]
    c["games"] += 1
    c["ammo>=30 at first"] += s.get("ammo", 0) >= 30
    c["volt>0 by then"] += s.get("voltium_collected", 0) > 0
    c["HIT.sentinel after"] += bool(hs)
    ours_fire = sum(1 for e in g.d["events"] if e[1] == "fire" and e[2] == us and e[3] == "sentinel" and r0 <= e[0] <= r0 + 40)
    c["our sentinel shots r0..r0+40 (sum)"] += ours_fire
print(dict(c)); print("ammo med", med(amm), "volt_coll med", med(volt), "Ti med", med(tis))
