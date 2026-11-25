"""V3 check (docs/verdict-arg8.md 7 V3): when does the spike beside a held harvester strike, relative to the round the
hold was taken and to our builders' turns in the same round? Reads the local reproductions (= server games) of the
hold arm (WORK/<gid>/local.replay26) in update order: per round, the index of each fire_turret on H and of each action
of our builders, and H's hp. Also the spike's birth round.
  python3 -I experiments/2026-11-25-build-c1b1/spike_phase.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-cf"))
import common  # noqa
import decode  # noqa
import scene  # noqa

CASES = [  # (gid prefix, take round, H, m) from experiments/2026-11-25-arg8-cf/README.md 3.1, every take with m >= 5 and H lost
    ("717d3fb1-3fce-4a43-8828-0e7f0cd64e2e_game_1", 70, (23, 1), 6),
    ("d5c79083-63f6-47d5-bc71-df90654f2df5_game_3", 65, (11, 5), 6),
    ("56462d0e-07a6-4242-aff4-a56355421f00_game_3", 48, (8, 1), 6),
    ("97f56ca1-a643-4645-999a-120194fdafb7_game_4", 132, (17, 16), 6),
    ("97f56ca1-a643-4645-999a-120194fdafb7_game_5", 45, (21, 25), 5),
    ("717d3fb1-3fce-4a43-8828-0e7f0cd64e2e_game_5", 179, (17, 9), 5),
]


def main():
    print("$ python3 -I experiments/2026-11-25-build-c1b1/spike_phase.py")
    gs, _ = common.load()
    byid = {g["gid"]: g for g in gs}
    for gid, r0, H, m in CASES:
        g = byid[gid]
        assert not g["holdout"]
        path = os.path.join(common.WORK, gid, "local.replay26")
        rp = decode.read_replay(path)
        ours = 0 if g["seat"] == "A" else 1
        live = {}
        for c in rp["map"].get("cores", []):
            live[c["id"]] = ("core", c["position"].get("x", 0), c["position"].get("y", 0), c.get("team", 0))
        hid = None
        print("== %s %s %s seat %s take r%d H%s m=%d" % (gid[:8], g["team"][:10], g["map"], g["seat"], r0, H, m))
        for r, turn in enumerate(rp["turns"]):
            seq = []
            for k_i, u in enumerate(turn.get("updates", [])):
                k = next(iter(u)); v = u[k]
                if k == "place_entity":
                    e = v["entity"]; kind = scene._kind(e); p = e.get("position", {})
                    live[e["id"]] = (kind, p.get("x", 0), p.get("y", 0), e.get("team", 0))
                    if kind == "spike" and e.get("team", 0) != ours and max(abs(p.get("x", 0) - H[0]), abs(p.get("y", 0) - H[1])) <= 1 and r0 - 30 <= r <= r0 + 12:
                        seq.append("%d:spike_born(%d,%d)id%d" % (k_i, p.get("x", 0), p.get("y", 0), e["id"]))
                    if kind == "harvester" and (p.get("x", 0), p.get("y", 0)) == H and e.get("team", 0) == ours:
                        hid = e["id"]
                elif k == "move_builder_bot" and v.get("id", 0) in live:
                    s = live[v.get("id", 0)]; to = v["to"]; live[v.get("id", 0)] = (s[0], to.get("x", 0), to.get("y", 0), s[3])
                    if s[3] == ours and r0 <= r <= r0 + 12:
                        seq.append("%d:move id%d->(%d,%d)" % (k_i, v.get("id", 0), to.get("x", 0), to.get("y", 0)))
                elif k == "builder_heal" and r0 - 1 <= r <= r0 + 12:
                    t = v["target"]
                    if (t.get("x", 0), t.get("y", 0)) == H:
                        seq.append("%d:heal_H id%d" % (k_i, v.get("id", 0)))
                elif k == "fire_turret" and r0 - 12 <= r <= r0 + 12:
                    t = v["to"]; f = v["from"]
                    if (t.get("x", 0), t.get("y", 0)) == H:
                        seq.append("%d:spike(%d,%d)_fires_H" % (k_i, f.get("x", 0), f.get("y", 0)))
                elif k == "update_hp" and v.get("id", 0) == hid and r0 - 12 <= r <= r0 + 12:
                    seq.append("%d:H_hp%+d" % (k_i, v["delta"]))
                elif k == "remove_entity" and v.get("id", 0) in live:
                    if v.get("id", 0) == hid and r0 - 12 <= r <= r0 + 12:
                        seq.append("%d:H_removed" % k_i)
                    del live[v.get("id", 0)]
            if seq:
                print("  r%d (t=%+d): %s" % (r, r - r0, "  ".join(seq)))


if __name__ == "__main__":
    main()
