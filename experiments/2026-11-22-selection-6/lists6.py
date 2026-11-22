#!/usr/bin/env python3
"""Selection argument 6: the fixed layer-3 game lists for raid.dry (no replay is opened; rows of scan6_games.jsonl).
Rules, fixed here before any branch is run:
  RAID     our v11 or v4d games, lost, trigger D12PRE (tables6.py) with an exposed cutting tile at d12; the first game per
           (opponent, map), v11 before v4d; branch 13 rounds before d12 (one round before the 12 dry rounds begin, >= 1)
  PROTECT  our v11 or v4d games, WON, with an enemy spike touching our line (TOUCH); every such game; branch 2 rounds
           before t0 (>= 1). The switch must stay silent in these.
Before a listed replay is opened the branch tool runs the holdout checks again (tools/replay/branch.py). No game on
lofoten, samso, inari or a sealed map can be in scan6_games.jsonl (scan6.py drops them before decoding); asserted here.

  python3 -I experiments/2026-11-22-selection-6/lists6.py > experiments/2026-11-22-selection-6/lists6.txt
writes layer3_lists.json."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FORBIDDEN = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}


def main():
    print("$ python3 -I experiments/2026-11-22-selection-6/lists6.py")
    R = [json.loads(l) for l in open(os.path.join(HERE, "scan6_games.jsonl"))]
    assert not any(r["map"] in FORBIDDEN for r in R)
    seen = set()
    raid, protect = [], []
    for r in sorted(R, key=lambda r: (r["tag"] != "v11", r["pop"] != "top8", r["gid"])):
        if r["gid"] in seen or r["tag"] not in ("v11", "v4d"):
            continue
        seen.add(r["gid"])
        s = r["samples"].get("d12")
        if (not r["won"] and r["d12"] is not None and (r["go"] is None or r["d12"] < r["go"]) and s is not None and s.get("exp", 0) >= 1):
            if (r["opp"], r["map"]) not in [(x["opp"], x["map"]) for x in raid]:
                raid.append({"gid": r["gid"], "opp": r["opp"], "map": r["map"], "tag": r["tag"], "pop": r["pop"], "t0": r["t0"], "d12": r["d12"],
                             "until": max(1, r["d12"] - 13), "their_conn": s["conn"], "best_cut": s["best_exp"]["cut"],
                             "walk": s["near_exp"]["dc"], "cover_spikes": s["espikes"]})
        if r["won"] and r["t0"] is not None:
            protect.append({"gid": r["gid"], "opp": r["opp"], "map": r["map"], "tag": r["tag"], "pop": r["pop"], "t0": r["t0"], "d12": r["d12"],
                            "go": r["go"], "fire": r["fire"], "until": max(1, r["t0"] - 2)})
    lists = {"RAID": raid, "PROTECT": protect}
    for k in ("RAID", "PROTECT"):
        maps = {}
        for x in lists[k]:
            maps[x["map"]] = maps.get(x["map"], 0) + 1
        print("%s: %d games; maps %s" % (k, len(lists[k]), json.dumps(maps, sort_keys=True)))
        for x in lists[k]:
            print("   %s" % json.dumps(x, sort_keys=True))
    with open(os.path.join(HERE, "layer3_lists.json"), "w") as fh:
        json.dump(lists, fh, indent=1, sort_keys=True)
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
