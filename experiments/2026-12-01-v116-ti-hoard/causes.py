"""Cause counts of the hoard games (docs/build-v116-ti-hoard-2026-12-01.md 1): python3 -I causes.py HOARD.jsonl DEC_DIR
HOARD.jsonl from hoard_list.py. Rules (the evidence of each class is in the doc; server replays carry no stdout, R-REP-01):
  race   inari / varanger: the scripted race (race.sched) is done by r80-98; inari's income is at the core-inlet cap
         (80 a round, docs/rule-mining-2026-12-01.md 1a), varanger's ores are all claimed. More spending cannot raise
         Ti collected (the first tiebreak); stock is the third.
  edge   our builders spend >= 30 % of their hoard-window rounds at core walk distance 14 / 15 (defend's far gate,
         heal_radius + 6 = 14) -- the defend / next-branch oscillation of 2 (local log: clk78/clk80_tjorn_B)
  noore  otherwise, lost: builders alive but no harvester task (local log: clk78_dovre_B -- explore / guard, task=False,
         ore claims finish typ 3/4 or nopath; Clankers holds the ores)
  spend  otherwise, won: the stock rose while the bot was building (harvesters built in the window)"""
import collections, json, os, sys


def dcore(c, x, y):
    return max(c[0] - x, 0, x - (c[0] + 1)) + max(c[1] - y, 0, y - (c[1] + 1))


C = collections.Counter(); cells = collections.defaultdict(collections.Counter)
for l in open(sys.argv[1]):
    o = json.loads(l)
    if o["map"] in ("inari", "varanger"):
        k = "race"
    else:
        d = json.load(open(os.path.join(sys.argv[2], o["gid"] + ".json")))
        us = o["seat"]; R = d["rounds"]
        ws = set(i for i, x in enumerate(R) if x[us]["titanium"] >= 500)
        c = [k_["pos"] for k_ in d["header"]["cores"] if k_["team"] == us][0]
        edge = alive = 0
        for e in d["lifetimes"]:
            if e["team"] != us or e["kind"] != "builder_bot":
                continue
            path = [(e["born"], e["x"], e["y"])] + [tuple(p) for p in (e.get("path") or [])]
            died = e["died"] if e["died"] is not None else len(R)
            j = 0; pos = (e["x"], e["y"])
            for r in range(max(e["born"], 0), min(died, len(R))):
                while j < len(path) and path[j][0] <= r:
                    pos = (path[j][1], path[j][2]); j += 1
                if r in ws:
                    alive += 1
                    edge += dcore(c, *pos) in (14, 15)
        k = "edge" if edge >= 0.3 * max(alive, 1) else ("noore" if o["res"] == "L" else "spend")
    C[(k, o["res"])] += 1
    cells[k][(o["opp"], o["map"], o["seat"], o["res"])] += 1
print("class x result:", sorted(C.items()))
for k, v in sorted(cells.items()):
    print(k, sorted(v.items()))
