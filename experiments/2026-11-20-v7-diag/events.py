#!/usr/bin/env python3
"""Event lines behind diagnosis.md (read only, tools/replay/decode.py). Replays are the ladder copies in the scratch
replay folder (ops/loss_tags.jsonl replay_path); neither game is a top-five, holdout or sealed-map game.
  python3 -I experiments/2026-11-20-v7-diag/events.py > experiments/2026-11-20-v7-diag/events.txt"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

TAGS = {json.loads(l)["key"]: json.loads(l) for l in open(os.path.join(ROOT, "ops", "loss_tags.jsonl"))}
TOP5 = {"we eat rocks", "Merch Trader", "Cookie SE", "AlphaDuck", "O(1)"}


def load(key):
    t = TAGS[key]
    assert t["opponent"]["team_name"] not in TOP5 and t["map"] not in ("sognefjord", "aland", "andoya", "gotland", "varanger")
    return t, decode.decode(t["replay_path"], True)


print("== 1. Lorem Ipsum lofoten fbafca68_5 (we are A)")
t, D = load("fbafca68-fb5a-41e2-b1e1-f001d86b7737_5")
core = [c for c in D["header"]["cores"] if c["team"] == "A"][0]["pos"]
print("our core", core, "entrance tiles", [(core[0] + dx, core[1] + dy) for dx, dy in ((0, -1), (1, -1), (2, 0), (2, 1), (0, 2), (1, 2), (-1, 0), (-1, 1))])
for e in D["events"]:
    if e[0] <= 120 and ((e[1] == "place" and e[4] in ("barrier", "conveyor") and max(abs(e[5] - core[0]), abs(e[6] - core[1])) <= 4)
                        or (e[1] == "remove" and e[3] == "A" and e[4] == "conveyor" and e[0] <= 60)
                        or (e[1] == "attack" and e[3] == "B" and e[0] <= 60)):
        print(" ", e)
print("  titanium collected A/B at r20, 100, 200, 999:", [(r, D["rounds"][r]["A"]["titanium_collected"], D["rounds"][r]["B"]["titanium_collected"]) for r in (20, 100, 200, 999)])

print("== 2. The Flotte Experience dovre 416dc61d_1 (we are A)")
t, D = load("416dc61d-ba70-4291-8529-c2ff97b78000_1")
core = [c for c in D["header"]["cores"] if c["team"] == "A"][0]["pos"]
fp = {(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)}
print("our core", core)
n = 0
for e in D["events"]:
    if e[1] == "place" and e[4] in ("sentinel", "gunner", "spike", "launcher", "barrier"):
        print(" ", e)
    elif e[1] == "remove" and e[4] in ("sentinel", "gunner", "spike", "harvester"):
        print(" ", e)
    elif e[1] == "damage" and e[4] == "core" and e[3] == "A" and n < 3:
        print(" ", e)
        n += 1
print("  our heals of our core, r80-121:", sum(1 for e in D["events"] if e[1] == "heal" and e[3] == "A" and 80 <= e[0] <= 121 and (e[6], e[7]) in fp))
for r in (50, 80, 90, 100, 110, 120):
    rr = D["rounds"][min(r, len(D["rounds"]) - 1)]
    print("  r%d A Ti %d Vcoll %d ammo %d core %d | B ammo %d Vcoll %d" % (r, rr["A"]["titanium"], rr["A"]["voltium_collected"], rr["A"]["ammo"], rr["A"]["core_hp"], rr["B"]["ammo"], rr["B"]["voltium_collected"]))
for lf in D["lifetimes"]:
    if lf["team"] == "A" and lf["kind"] == "builder_bot":
        pts = [p for p in lf.get("path", []) if 80 <= p[0] <= 121]
        print("  our builder %d born r%d: first %s last %s (r, x, y) in r80-121" % (lf["id"] % 1000, lf["born"], pts[:1], pts[-1:]))
