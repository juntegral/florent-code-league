"""How long did the enemy builder stand before a harmful build beside my harvester / line? (v117: what the safe guard's
spike rule - only beside an intruder that stood still beside a damaged building of mine - can reach)
  python3 -I still117.py REPLAY:SEAT [REPLAY:SEAT ...]
Per enemy harmful build (spike, sentinel, gunner, launcher, barrier within Chebyshev 1 of a standing harvester / conveyor /
splitter of mine; run117 e_harm) the enemy builder orthogonally beside the build tile (the builder that built it; builds
go only on an orthogonal neighbour), and
  stood  = the rounds it had stood on that tile before the build (0 = it stepped there this round or the round before),
  hurt   = a building of mine orthogonally beside the builder had lost HP by then (it was attacking it).
Prints the counts of stood 0 / 1 / 2-4 / 5+ and of hurt, and the harmful builds by a builder that stood >= 1 and was beside
a hurt building of mine (what the safe spike rule could have answered a round before)."""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

HARM = ("spike", "sentinel", "gunner", "launcher", "barrier")


def scan(rep, us):
    rp = D.read_replay(rep)
    th = "B" if us == "A" else "A"
    ents = {}       # id -> [team, kind, x, y, hp, maxhp, since]
    out = []
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                t = D.team_name(e.get("team", 0))
                x, y = D._pos(e.get("position"))
                new = e["id"] not in ents
                ents[e["id"]] = [t, k, x, y, e.get("hp", 0), e.get("max_hp", 0) or e.get("hp", 0), r]
                if new and t == th and k in HARM:
                    mine = [v for v in ents.values() if v[0] == us and v[1] in ("harvester", "conveyor", "splitter")]
                    if not any(max(abs(x - v[2]), abs(y - v[3])) <= 1 for v in mine):
                        continue
                    bs = [v for v in ents.values() if v[0] == th and v[1] == "builder_bot" and abs(x - v[2]) + abs(y - v[3]) == 1]
                    if not bs:
                        out.append((None, None))
                        continue
                    b = min(bs, key=lambda v: r - v[6])
                    hurt = any(v[0] == us and v[1] != "builder_bot" and v[4] < v[5] and abs(v[2] - b[2]) + abs(v[3] - b[3]) == 1
                               for v in ents.values())
                    out.append((r - b[6], hurt))
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                v = ents.get(m.get("id"))
                if v is not None:
                    v[2], v[3] = D._pos(m.get("to"))
                    v[6] = r
            elif "update_hp" in u:
                h = u["update_hp"]
                v = ents.get(h.get("id"))
                if v is not None:
                    v[4] += h.get("delta", 0)
            elif "remove_entity" in u:
                ents.pop(u["remove_entity"].get("id", 0), None)
    return out


def main():
    tot = []
    for a in sys.argv[1:]:
        rep, seat = a.rsplit(":", 1)
        o = scan(rep, seat)
        tot += o
        print(os.path.basename(rep)[:18], seat, "harmful builds", len(o), "stood>=1", sum(1 for s, h in o if s and s >= 1),
              "stood>=1 & hurt", sum(1 for s, h in o if s and s >= 1 and h))
    c = Counter("none" if s is None else "0" if s == 0 else "1" if s == 1 else "2-4" if s <= 4 else "5+" for s, h in tot)
    print("ALL", len(tot), dict(c), "hurt", sum(1 for s, h in tot if h), "stood>=1 & hurt",
          sum(1 for s, h in tot if s is not None and s >= 1 and h))


if __name__ == "__main__":
    main()
