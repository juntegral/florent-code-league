"""Our spikes placed on a tile that earlier held our conveyor (since removed), per game, with the round the conveyor
went and whether a conveyor of ours pointed into that tile when the spike went up (the line now ends in our spike)."""
import json, os, collections
US = {"13186980-ffe2-49b3-970a-79e8f18fd86b_game_5": "B", "13186980-ffe2-49b3-970a-79e8f18fd86b_game_4": "B",
      "13186980-ffe2-49b3-970a-79e8f18fd86b_game_3": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_6": "B",
      "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_5": "B", "dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_3": "B",
      "8eecc810-c5f4-480c-bed6-6791d493e339_game_1": "A"}
DV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
for g, us in US.items():
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dec", g + ".json")))
    life = {l["id"]: l for l in d["lifetimes"]}
    conv_gone = {}; live = {}; n = 0; tot = 0; rows = []
    for e in d["events"]:
        if e[3] != us: continue
        if e[1] == "place" and e[4] == "conveyor": live[(e[5], e[6])] = e[2]
        if e[1] == "remove" and e[4] == "conveyor": live.pop((e[5], e[6]), None); conv_gone[(e[5], e[6])] = e[0]
        if e[1] == "place" and e[4] == "spike":
            tot += 1; t = (e[5], e[6])
            if t in conv_gone:
                n += 1
                feeders = []
                for s, cid in live.items():
                    dr = life.get(cid, {}).get("dir")
                    if dr in DV and (s[0] + DV[dr][0], s[1] + DV[dr][1]) == t: feeders.append(s)
                rows.append("r%d spike %s (our conveyor gone r%d)%s" % (e[0], t, conv_gone[t], " fed by our conveyor %s" % feeders if feeders else ""))
    print(g[:8], g[-6:], "our spikes %d, on a former own-conveyor tile %d" % (tot, n))
    for x in rows: print("   ", x)
