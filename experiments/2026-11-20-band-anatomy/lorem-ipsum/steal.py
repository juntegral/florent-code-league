#!/usr/bin/env python3
"""Resource moves that start in one team's building and end in the other team's building (decode.py flow_in_cross_total,
JS-status interpretation, tools/replay/schema.md event 4), for both sides, at r100/200/end, plus the enemy's voltium
collected and their own harvesters on voltium ore. Usage: python3 -I steal.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    D = decode.decode(g["replay"], True); R = D["rounds"]; T = len(R); us = g["us"]; them = "B" if us == "A" else "A"
    rows = D["header"]["rows"]
    cps = [r for r in (100, 200) if r < T] + [T - 1]
    row = {"id": g["id"], "W": g["won"],
           "into_them_from_us": {r: R[r][them]["flow_in_cross_total"] for r in cps},
           "into_us_from_them": {r: R[r][us]["flow_in_cross_total"] for r in cps},
           "their_volt_collected": {r: R[r][them]["voltium_collected"] for r in cps},
           "their_harv_on_voltium": sum(1 for l in D["lifetimes"] if l["team"] == them and l["kind"] == "harvester" and rows[l["y"]][l["x"]] == "4"),
           "first_cross_into_them": next((r for r in range(T) if R[r][them]["flow_in_cross_total"] > 0), None)}
    res.append(row); print(json.dumps(row))
json.dump(res, open(sys.argv[2], "w"), indent=1)
