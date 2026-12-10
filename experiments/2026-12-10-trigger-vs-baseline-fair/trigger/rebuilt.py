"""Tiles where our harvester/conveyor was placed again after being destroyed by enemy fire (not our own destroy):
count of such rebuilds per tile, and which enemy shooter (kind at tile) killed it most. One line per tile with >= 3."""
import json, sys, os, collections
US = {"13186980-ffe2-49b3-970a-79e8f18fd86b_game_5": "B", "13186980-ffe2-49b3-970a-79e8f18fd86b_game_4": "B",
      "13186980-ffe2-49b3-970a-79e8f18fd86b_game_3": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_6": "B",
      "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_5": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_3": "B",
      "8eecc810-c5f4-480c-bed6-6791d493e339_game_1": "A"}
for g, us in US.items():
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dec", g + ".json")))
    th = "A" if us == "B" else "B"
    fire = collections.defaultdict(list)
    for e in d["events"]:
        if e[1] == "fire" and e[2] == th: fire[(e[6], e[7])].append((e[0], e[3], (e[4], e[5])))
    killed = collections.defaultdict(list)
    for e in d["events"]:
        if e[1] == "remove" and e[3] == us and e[4] in ("harvester", "conveyor"):
            t = (e[5], e[6]); src = [f for f in fire[t] if e[0] - 1 <= f[0] <= e[0]]
            if src: killed[t].append((e[0], e[4], src[-1][1], src[-1][2]))
    for t, ks in killed.items():
        if len(ks) >= 3:
            sh = collections.Counter((k[2], k[3]) for k in ks).most_common(1)[0]
            print(g[:8], g[-6:], "tile", t, ks[0][1], "killed by enemy fire %d times r%d-r%d; top shooter %s x%d" % (len(ks), ks[0][0], ks[-1][0], sh[0], sh[1]))
