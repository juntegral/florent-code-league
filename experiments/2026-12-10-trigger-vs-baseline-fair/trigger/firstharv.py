"""Our first harvesters per game: round, tile, ore (Ti/V); first sentinel/gunner round; Ti collected at r100/r200;
and Ti/Voltium ore tiles within Chebyshev 8 of our core (rule-free count, just the map)."""
import json, sys, glob, os
US = {"13186980-ffe2-49b3-970a-79e8f18fd86b_game_5": "B", "13186980-ffe2-49b3-970a-79e8f18fd86b_game_4": "B",
      "13186980-ffe2-49b3-970a-79e8f18fd86b_game_3": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_6": "B",
      "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_5": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_3": "B",
      "8eecc810-c5f4-480c-bed6-6791d493e339_game_1": "A"}
for g, us in US.items():
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dec", g + ".json")))
    rows = d["header"]["rows"]; core = [c["pos"] for c in d["header"]["cores"] if c["team"] == us][0]
    hv = []; tur = []
    for e in d["events"]:
        if e[1] == "place" and e[3] == us:
            if e[4] == "harvester" and len(hv) < 6: hv.append("r%d(%d,%d)%s" % (e[0], e[5], e[6], {"2": "Ti", "4": "V"}.get(rows[e[6]][e[5]], "?")))
            if e[4] in ("sentinel", "gunner") : tur.append("r%d %s(%d,%d)" % (e[0], e[4], e[5], e[6]))
    rd = d["rounds"]
    ti = sum(1 for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == "2" and max(abs(x - core[0] - .5), abs(y - core[1] - .5)) <= 8.5)
    vo = sum(1 for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == "4" and max(abs(x - core[0] - .5), abs(y - core[1] - .5)) <= 8.5)
    print(g[:8], g[-6:], "core", core, "Ti/V ore within 8: %d/%d" % (ti, vo))
    print("   first harvesters:", " ".join(hv))
    print("   ammo turrets:", " ".join(tur[:6]), "| Ti coll r100 %s r200 %s" % (rd[min(100, len(rd)-1)][us]["titanium_collected"], rd[min(200, len(rd)-1)][us]["titanium_collected"]))
