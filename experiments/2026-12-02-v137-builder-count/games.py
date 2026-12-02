"""v137: list server games (version >= 85, top opponents), drop held-out ones, mark which replays are cached.

Usage: python3 -I games.py CACHE_DIR OUT.json
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from holdout import Holdout  # noqa: E402

OPPS = ("TF", "Clankers", "Fable Maximus", "O(1)", "Pantheon", "Merch Trader")


def main():
    cache, outp = sys.argv[1], sys.argv[2]
    H = Holdout(ROOT)
    have = set(os.listdir(cache)) if os.path.isdir(cache) else set()
    out, held, miss = [], 0, 0
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        r = json.loads(line)
        try:
            v = int(r.get("version"))
        except (TypeError, ValueError):
            continue
        if v < 85 or r.get("opp") not in OPPS:
            continue
        if H.why(r["match_id"], r["map"], r.get("opp_id")):
            held += 1
            continue
        fn = "%s_game_%s.replay26" % (r["match_id"], r["game"])
        d = {k: r.get(k) for k in ("gid", "match_id", "game", "map", "seat", "opp", "result", "cond", "rounds", "version")}
        d["have"] = fn in have
        miss += not d["have"]
        out.append(d)
    json.dump(out, open(outp, "w"))
    print(len(out), "held", held, "missing", miss)
    print(collections.Counter(r["result"] for r in out), collections.Counter(r["opp"] for r in out))


if __name__ == "__main__":
    main()
