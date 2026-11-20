#!/usr/bin/env python3
"""Per-game losstag metrics and graphfeat series firsts, one line per game (counts from tool outputs).
Usage: python3 -I summary.py games.json OUT.json"""
import json, sys, os
D = os.path.dirname(os.path.abspath(sys.argv[1]))
G = json.load(open(sys.argv[1]))["games"]
out = []
for g in G:
    L = json.load(open(os.path.join(D, "losstag", g["id"] + ".json")))
    F = json.load(open(os.path.join(D, "graphfeat", g["id"] + ".json")))
    m = L["metrics"]; u = m["sides"]["us"]; t = m["sides"]["them"]
    row = dict(id=g["id"], W=g["won"], rounds=g["rounds"], wc=g["win_condition"], tags=[x["tag"] for x in L["tags"]],
               us_ti=[u["ti_collected"].get(k) for k in ("50", "100", "200")] + [u["ti_collected_final"]],
               them_ti=[t["ti_collected"].get(k) for k in ("50", "100", "200")] + [t["ti_collected_final"]],
               us_first_harv=u["first_harvester"], them_first_harv=t["first_harvester"],
               us_core_first_hit=u["core_first_hit"], them_core_first_hit=t["core_first_hit"],
               us_core_min=u["core_hp_min"], them_core_min=t["core_hp_min"],
               us_spike_kills=len(u["spike_kill_rounds"]), them_spike_kills=len(t["spike_kill_rounds"]),
               us_killed_by_spike=u["killed_by_spike"], them_builders_lost=t["builders_lost"], us_builders_lost=u["builders_lost"],
               strike_max=m["strike"]["max_phase"], firsts=F.get("firsts") or F.get("first"))
    out.append(row)
    print(json.dumps(row))
json.dump(out, open(sys.argv[2], "w"), indent=1)
