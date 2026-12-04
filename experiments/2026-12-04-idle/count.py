"""Early idle builders and enemy spikes on our harvesters, over server replays (our seat = file suffix).
python3 -I count.py OUT.jsonl REPLAY..."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

SC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
      "builder_bot": 20, "gunner": 20, "sentinel": 20}


def nb8(x, y):
    return [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def nb4(x, y):
    return [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]


def one(path):
    us = re.search(r"_([AB])\.r26$", path).group(1)
    th = "B" if us == "A" else "A"
    g = Game(path)
    d = g.d
    rows = g.rows
    T = len(g._snap)
    env = {}
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            env[(x, y)] = int(v)
    life = g.life
    acts = {}            # builder id -> set of rounds it acted
    heals = {}           # (round) -> list of (team, target tile)
    for e in d["events"]:
        if e[1] in ("build_action", "heal", "attack"):
            acts.setdefault(e[2], set()).add(e[0])
        if e[1] == "heal":
            heals.setdefault(e[0], []).append((e[3], (e[6], e[7])))
    out = {"file": os.path.basename(os.path.dirname(path)) + "/" + os.path.basename(path), "us": us,
           "winner": d["result"].get("winner"), "idle": [], "spk": []}

    def state(r):
        ents = g.entities(min(r, T - 1))
        return ents

    # ---------------- 1 early idle (r0-150)
    pos = {}             # id -> list of (r, x, y)
    harv_snap = {}
    for r in range(min(151, T)):
        for en in g.entities(r):
            if en["team"] == us and en["kind"] == "builder_bot":
                pos.setdefault(en["id"], []).append((r, en["x"], en["y"]))
    for bid, pl in pos.items():
        a = acts.get(bid, set())
        run = []
        for (r, x, y) in pl + [(None, None, None)]:
            if run and r is not None and (x, y) == (run[-1][1], run[-1][2]) and r == run[-1][0] + 1 and r not in a:
                run.append((r, x, y))
                continue
            if len(run) >= 5:
                r0, r1 = run[0][0], run[-1][0]
                x0, y0 = run[0][1], run[0][2]
                ents = g.entities(r0)
                occ = {(en["x"], en["y"]): en for en in ents if en["kind"] != "builder_bot"}
                scale = 1.0 + sum(SC.get(en["kind"], 0) for en in ents if en["team"] == us) / 100.0
                hcost = int(20 * scale)
                tis = [d["rounds"][rr][us]["titanium"] for rr in range(r0, r1 + 1)]
                ore = [t for t in nb4(x0, y0) if env.get(t) == 2 and t not in occ]
                # Ti ore tiles beside the builder at the start; what became of them during the run and 15 after
                fate = None
                for e in d["events"]:
                    if e[1] == "place" and e[4] == "harvester" and (e[5], e[6]) in ore and r0 <= e[0] <= r1 + 15:
                        fate = ("ours" if e[3] == us else "theirs", e[0])
                        break
                # our harvesters within 4 (Chebyshev) of the builder hit / lost during the run or 10 after
                hl = []
                for e in d["events"]:
                    if e[1] in ("damage", "remove") and e[3] == us and e[4] == "harvester" and r0 <= e[0] <= r1 + 10 \
                            and max(abs(e[5] - x0), abs(e[6] - y0)) <= 4:
                        hl.append((e[0], e[1], e[5], e[6]))
                out["idle"].append({"b": bid, "r0": r0, "r1": r1, "x": x0, "y": y0, "timin": min(tis), "timax": max(tis),
                                    "hcost": hcost, "ore": ore, "fate": fate, "hl": hl,
                                    "dcore": None})
            run = [(r, x, y)] if r is not None else []
    # ---------------- 2 enemy spikes beside our harvesters (whole game)
    places = [e for e in d["events"] if e[1] == "place"]
    removes = {}
    for e in d["events"]:
        if e[1] == "remove":
            removes[e[2]] = e[0]
    for e in places:
        if e[3] != th or e[4] != "spike":
            continue
        r0, sx, sy, sid = e[0], e[5], e[6], e[2]
        die = removes.get(sid, T)
        ents = g.entities(min(r0, T - 1))
        hv = [en for en in ents if en["team"] == us and en["kind"] == "harvester" and (en["x"], en["y"]) in nb8(sx, sy)]
        if not hv:
            continue
        tiles = {(en["x"], en["y"]): en["id"] for en in hv}
        # our answer spike beside it
        ans = None
        for f in places:
            if f[3] == us and f[4] == "spike" and r0 <= f[0] <= die and (f[5], f[6]) in nb8(sx, sy):
                ans = f[0]
                break
        # heals by us on those harvester tiles while the spike stands
        nh = 0
        first_heal = None
        for rr in range(r0, min(die, T - 1) + 1):
            for (tm, t) in heals.get(rr, []):
                if tm == us and t in tiles:
                    nh += 1
                    if first_heal is None:
                        first_heal = rr
        # harvester deaths while the spike stood
        hdie = [removes[i] for i in tiles.values() if i in removes and removes[i] <= die]
        # nearest builder of ours (Manhattan to a stand tile of a harvester: orthogonal, outside the spike's reach)
        reach = set(nb8(sx, sy)) | {(sx, sy)}
        occ = {(en["x"], en["y"]) for en in ents if en["kind"] != "builder_bot"}
        stands = set()
        for t in tiles:
            for v in nb4(*t):
                if v not in reach and v not in occ and env.get(v) not in (1, None):
                    stands.add(v)
        bd = [min((abs(en["x"] - v[0]) + abs(en["y"] - v[1]) for v in stands), default=99)
              for en in ents if en["team"] == us and en["kind"] == "builder_bot"]
        scale = 1.0 + sum(SC.get(en["kind"], 0) for en in ents if en["team"] == us) / 100.0
        out["spk"].append({"r": r0, "x": sx, "y": sy, "die": die if die < T else None, "nh": len(tiles),
                           "ans": ans, "heals": nh, "fheal": first_heal, "hdie": sorted(hdie),
                           "bdist": min(bd, default=99), "ti": d["rounds"][r0][us]["titanium"],
                           "spcost": int(20 * scale)})
    return out


def main():
    with open(sys.argv[1], "w") as f:
        for p in sys.argv[2:]:
            try:
                f.write(json.dumps(one(p)) + "\n")
            except Exception as ex:  # noqa: BLE001
                f.write(json.dumps({"file": p, "err": str(ex)[:200]}) + "\n")
            f.flush()


main()
