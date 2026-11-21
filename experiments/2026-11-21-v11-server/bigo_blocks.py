#!/usr/bin/env python3
"""Big O blocks (opponent submission 25 x map; band games only, held-out and sealed never) side by side: v11 (version 10),
v10 (version 9), v4d (version 5). From switch_scenes.jsonl (timeline, departures) and the scene rows (hits, heals, kills,
alerts): per game the plan rounds, every departure with cls and squad, builders alive, titanium, the home pressure
(enemy builder attacks on our line tiles, line kills, heals), result. Opens no replay.
  python3 -I experiments/2026-11-21-v11-server/bigo_blocks.py > bigo_blocks.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
V10S = os.path.join(HERE, "..", "2026-11-21-v10-server")
NAME = {10: "v11", 9: "v10", 5: "v4d"}


def rd(p):
    return [json.loads(l) for l in open(p) if l.strip()]


sw = {x["gid"]: x for x in rd(os.path.join(HERE, "switch_scenes.jsonl"))}
sc = {x["meta"]["gid"]: x for x in rd(os.path.join(HERE, "scene_v11.jsonl"))}
sc.update({x["meta"]["gid"]: x for x in rd(os.path.join(V10S, "scene_server.jsonl"))})
rows = [x for x in sw.values() if x["meta"]["opponent"] == "Big O"]
maps = ["senja", "fano", "dovre", "hallands", "tjorn", "heimaey", "oresund"]
for m in maps:
    print("==== Big O %s" % m)
    for v in (10, 9, 5):
        for x in sorted([x for x in rows if x["meta"]["map"] == m and x["meta"]["version"] == v], key=lambda x: x["meta"]["completed_at"]):
            g = x["meta"]
            t = x["timeline"]
            s = sc.get(g["gid"], {})
            hits = s.get("hits", [])
            kills = s.get("kills", [])
            first_hit = min([e["r0"] for e in hits] or [None]) if hits else None
            deps = " ".join("r%d/c%d/sq%d/b%d" % (d["r"], d["cls"], len(d["squad_r3"]), d["builders"]) for d in x["deps"])
            print("  %s %s seat %s %s r%-4s %-18s GO %-4s PLACE %-4s FIRE %-4s | deps %-30s | bld %s | Ti %s end %d coll %d | "
                  "1st hit r%s, hit eps %d (healed %d), line kills %d (hit %d), cls rounds %s" % (
                      NAME[v], g["match_id"][:8], g["us"], "W" if g["won"] else "L", t["turns"], g["win_condition"],
                      t["go"], t["place"], t["fire"], deps, t["builders"], t["ti"], t["ti_end"], t["ticoll_end"], first_hit,
                      len(hits), sum(1 for e in hits if e["heals"]), len(kills), sum(1 for k in kills if k["hit"]),
                      s.get("cls_rounds")))
