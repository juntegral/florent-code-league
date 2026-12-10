"""Per game: final stock, collected, built/lost harvesters, both sides; us side from argv table."""
import json, glob, os, sys
US = {"13186980-ffe2-49b3-970a-79e8f18fd86b_game_5": "B", "13186980-ffe2-49b3-970a-79e8f18fd86b_game_4": "B",
      "13186980-ffe2-49b3-970a-79e8f18fd86b_game_3": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_6": "B",
      "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_5": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_3": "B",
      "8eecc810-c5f4-480c-bed6-6791d493e339_game_1": "A"}
for g, us in US.items():
    d = json.load(open(os.path.join(os.path.dirname(__file__), "dec", g + ".json")))
    res = d["result"]; th = "A" if us == "B" else "B"
    print(g[:8], g[-6:], "map %dx%d" % (d["header"]["width"], d["header"]["height"]), "pit", d["header"]["pit"] is not None)
    for side, nm in ((us, "us"), (th, "them")):
        s = side.lower()
        print("  %-4s stock %6d collected %6d  built %s  lost %s" % (nm, res[s + "_titanium"], res[s + "_titanium_collected"],
              res["built"][side], res["lost"][side]))
    for rr in (100, 200, 400, 600, 800, 950):
        if rr < len(d["rounds"]):
            R = d["rounds"][rr]
            print("   r%d us ti %d col %d harv %d bots %d | them ti %d col %d harv %d bots %d" % (rr, R[us]["titanium"], R[us]["titanium_collected"], R[us]["kinds"].get("harvester", 0), R[us]["kinds"].get("builder_bot", 0),
                  R[th]["titanium"], R[th]["titanium_collected"], R[th]["kinds"].get("harvester", 0), R[th]["kinds"].get("builder_bot", 0)))
