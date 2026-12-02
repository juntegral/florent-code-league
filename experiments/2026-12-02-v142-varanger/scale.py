"""Scale timeline of one team in a replay (doc 1334: conveyor / splitter / barrier / mine +1, harvester +5, launcher /
spike +10, builder / gunner / sentinel +20): per round from R0 the scale after the round, the harvester cost floor(scale/5),
the slack to the next lower cost (scale % 5 + 1), the team's live buildings by kind and the tuple.
  python3 -I scale.py REPLAY TEAM [R0]"""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20, "core": 0}
d = decode.decode(sys.argv[1], with_entities=True)
T = sys.argv[2]
R0 = int(sys.argv[3]) if len(sys.argv) > 3 else 900
L = [e for e in d["lifetimes"] if e["team"] == T and e["kind"] != "core"]
for r in range(R0, len(d["rounds"])):
    live = [e for e in L if e["born"] <= r and (e["died"] is None or e["died"] > r)]
    s = 100 + sum(SHARE[e["kind"]] for e in live)
    k = collections.Counter(e["kind"] for e in live)
    x = d["rounds"][r][T]
    print(r, "scale", s, "hcost", 20 * s // 100, "slack", s % 5 + 1, dict(k),
          (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"]))
