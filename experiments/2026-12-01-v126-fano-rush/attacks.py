#!/usr/bin/env python3
"""Enemy builder attacks up to round N in the fano server games (rows since MINV, named opponents): per game the count
of attacks on an empty-looking tile (no building of ours) vs on our mines vs on our other buildings, and every
enemy builder step onto a tile orthogonally next to one of our live mines (did it ever step ON one).
python3 -I attacks.py REPLAYDIR MAP MINV N OPP [OPP...]"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    rep, mp, minv, N = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    opps = sys.argv[5:]
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    seen = set()
    tot = {}
    for r in rows:
        v = r.get("version") or 0
        if r.get("map") != mp or v < minv or "match_id" not in r or r.get("opp") not in opps:
            continue
        k = (r["match_id"], r["game"])
        if k in seen:
            continue
        seen.add(k)
        p = os.path.join(rep, "%s_game_%d.replay26" % k)
        if not os.path.exists(p):
            continue
        d = D.decode(p, with_entities=True)
        us = r["seat"]
        th = "B" if us == "A" else "A"
        # our buildings alive per tile per round (from lifetimes)
        ours = [l for l in d["lifetimes"] if l["team"] == us and l["kind"] not in ("builder_bot", "core")]

        def at(t, x, y):
            for l in ours:
                if l["x"] == x and l["y"] == y and l["born"] <= t and (l["died"] is None or l["died"] >= t):
                    return l["kind"]
            return None
        c = Counter()
        mine_hits = []
        for e in d["events"]:
            if e[1] == "attack" and e[3] == th and e[0] <= N:
                k2 = at(e[0], e[6], e[7])
                c[k2 or "empty"] += 1
                if k2 == "mine":
                    mine_hits.append("r%d(%d,%d)" % (e[0], e[6], e[7]))
        # steps beside / onto our mines
        mines = [l for l in ours if l["kind"] == "mine"]
        beside = on = 0
        for l in d["lifetimes"]:
            if l["team"] != th or l["kind"] != "builder_bot":
                continue
            for q in l.get("path", []):
                t, x, y = q
                if t > N:
                    break
                for m in mines:
                    if m["born"] <= t and (m["died"] is None or m["died"] >= t):
                        dd = abs(m["x"] - x) + abs(m["y"] - y)
                        if dd == 1:
                            beside += 1
                        elif dd == 0:
                            on += 1
        key = (r["opp"], us)
        T = tot.setdefault(key, Counter())
        T.update(c)
        T["beside"] += beside
        T["on"] += on
        T["games"] += 1
        print("%s %s %s g%d attacks<=r%d %s | mine hits %s | steps beside a live mine %d, onto %d" % (
            r["opp"], us, r["match_id"][:8], r["game"], N, dict(c), " ".join(mine_hits[:8]), beside, on))
    print("--- totals")
    for k in sorted(tot):
        print(k, dict(tot[k]))


if __name__ == "__main__":
    main()
