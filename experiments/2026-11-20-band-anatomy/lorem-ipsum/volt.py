#!/usr/bin/env python3
"""Our voltium stock in bots/v4d strike units (ammo//2 + voltium, strike.py:69-70) per game: max, first round >= 60
(depart_volt, config.py:21) and >= 140 (fire_volt), voltium collected; our harvesters ever placed on voltium ore; the enemy's
voltium collected. ammo/voltium are decoder fields of status JS (tools/replay/schema.md Player 7-9).
Usage: python3 -I volt.py games.json OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
G = json.load(open(sys.argv[1]))["games"]
res = []
for g in G:
    D = decode.decode(g["replay"], True); R = D["rounds"]; T = len(R); us = g["us"]; them = "B" if us == "A" else "A"
    rows = D["header"]["rows"]
    stock = [R[r][us]["ammo"] // 2 + R[r][us]["voltium"] for r in range(T)]
    f60 = next((r for r in range(T) if stock[r] >= 60), None); f140 = next((r for r in range(T) if stock[r] >= 140), None)
    vharv = [l for l in D["lifetimes"] if l["kind"] == "harvester" and rows[l["y"]][l["x"]] == "4"]
    row = {"id": g["id"], "W": g["won"], "stock_max": max(stock), "first_stock60": f60, "first_stock140": f140,
           "our_volt_collected_end": R[-1][us]["voltium_collected"], "their_volt_collected_end": R[-1][them]["voltium_collected"],
           "our_voltium_harvesters": [[l["born"], l["died"]] for l in vharv if l["team"] == us],
           "their_voltium_harvesters": len([l for l in vharv if l["team"] == them])}
    res.append(row); print(json.dumps(row))
json.dump(res, open(sys.argv[2], "w"), indent=1)
