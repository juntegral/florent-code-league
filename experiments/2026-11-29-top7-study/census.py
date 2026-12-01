"""Census: decoded games (ops/features) per top-7 team, split by opponent kind, with replay availability.
Usage: python3 -I experiments/2026-11-29-top7-study/census.py"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOP7, US, feature_games, replay_path  # noqa: E402

LADDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "loop", "ladder", "20261129T125742Z-ladder.json")
rank = {t["team_id"]: t["rank"] for t in json.load(open(LADDER))["teams"]}

cnt = collections.defaultdict(collections.Counter)
maps = collections.defaultdict(collections.Counter)
vers = collections.defaultdict(collections.Counter)
for f in feature_games():
    for s in "AB":
        t = f["teams"][s]
        if t["team_id"] not in TOP7:
            continue
        o = f["teams"]["B" if s == "A" else "A"]
        name = TOP7[t["team_id"]]
        kind = "vs_us" if o["team_id"] == US else ("vs_top7" if o["team_id"] in TOP7 else
                                                     ("vs_top20" if rank.get(o["team_id"], 99) <= 20 else "vs_other"))
        cnt[name][kind] += 1
        cnt[name]["won_" + kind] += f["winner_side"] == s
        cnt[name]["replay_" + kind] += replay_path(f["match_id"], f["game"]) is not None
        maps[name][f["map"]] += 1
        vers[name][t["version"]] += 1
for name in TOP7.values():
    c = cnt[name]
    print(name, {k: c[k] for k in sorted(c)})
    print("   maps", dict(maps[name].most_common()))
    print("   versions", dict(sorted(vers[name].items(), key=lambda kv: -(kv[0] or 0))))
