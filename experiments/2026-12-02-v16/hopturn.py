"""Does a thrown builder act in the round it lands? From the replay update stream (not our DL lines): for every throw
(a builder moved by more than one tile in one update, i.e. a launch) count whether the same builder has a later update of
its own in the same round (move, build, attack, heal) and in which round it acts next.
  python3 -I experiments/2026-12-02-v16/hopturn.py REPLAY [REPLAY...]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

same = nxt = other = 0
for path in sys.argv[1:]:
    rp = decode.read_replay(path)
    pos = {}
    for r, turn in enumerate(rp.get("turns", [])):
        ups = []
        for k, v in turn.items():
            if isinstance(v, list):
                ups += [u for u in v if isinstance(u, dict)]
        thrown = {}
        acted_after = set()
        for u in ups:
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                if "builder_bot" in e:
                    p = e.get("position", {})
                    pos[e.get("id", 0)] = (p.get("x", 0), p.get("y", 0))
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                i = m.get("id", 0)
                t = m.get("to", {})
                q = (t.get("x", 0), t.get("y", 0))
                p = pos.get(i)
                if i in thrown:
                    acted_after.add(i)
                if p is not None and abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1:
                    thrown[i] = r
                pos[i] = q
            else:
                for key in ("builder_build", "builder_attack", "builder_heal"):
                    if key in u and u[key].get("id", 0) in thrown:
                        acted_after.add(u[key].get("id", 0))
        for i in thrown:
            if i in acted_after:
                same += 1
            else:
                nxt += 1
print("throws=%d acted_same_round_after_landing=%d not=%d" % (same + nxt, same, nxt))
