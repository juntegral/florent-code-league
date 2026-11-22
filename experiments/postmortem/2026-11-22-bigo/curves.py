"""Step 1 curves per game from read_pm.json: at fixed rounds, for us (A) and Big O (B): connected harvesters, titanium
stock, ammo, builders, titanium collected; and our store phase (0 PREP, 1 GO, 2 PLACE, 3 FIRE; bots/v13/comms.py).
Usage: python3 -I curves.py > curves.txt"""
import json
import os
G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "read_pm.json")))
MARKS = (0, 10, 20, 30, 40, 60, 80, 100, 150, 200, 300, 400, 500, 700, 850, 999)
for g in G:
    c = g["curves"]
    print("game %d %s (winner %s, %s)" % (g["game"], g["map"], g["winner"], g["win_condition"]))
    print("    r   | conn  A  B | Ti stock  A    B | ammo  A   B | builders A B | Ti collected  A      B   | phase")
    for r in MARKS:
        if r >= len(c["F"]["conn"]):
            continue
        F, O = c["F"], c["O"]
        print("  r%-4d |      %2d %2d |      %5d %5d |    %4d %4d |        %2d %2d |      %6d %6d | %s" % (
            r, F["conn"][r], O["conn"][r], F["ti"][r], O["ti"][r], F["ammo"][r], O["ammo"][r], F["bld"][r], O["bld"][r],
            F["ti_col"][r], O["ti_col"][r], c["phase"][r]))
