"""Per-replay economy/army timeline for our side and the opponent (server replays, file NAME_map_SIDE.r26, SIDE = ours).
  python3 -I summ.py REPLAY...   prints, per replay: result, then rows at R in RS for us (U) and them (T):
  Ti collected, Ti stored, Volt collected, ammo, builders, harvesters, conveyors, sentinels, gunners, barriers, core hp;
  our builder spawn rounds; first round our core took damage; our turret placements (round kind tile)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
RS = (50, 100, 150, 200, 300, 400, 500, 700, 1000)
K = [("builder_bot", "bld"), ("harvester", "hv"), ("conveyor", "cv"), ("splitter", "sp"), ("sentinel", "sen"),
     ("gunner", "gun"), ("launcher", "lch"), ("spike", "spk"), ("barrier", "bar"), ("mine", "mine")]
for path in sys.argv[1:]:
    nm = os.path.basename(path)[:-4]
    us = nm.split("_")[-1]; th = "B" if us == "A" else "A"
    d = D.decode(path)
    res = d["result"]
    print("==", nm, "winner", "US" if res["winner"] == us else "THEM", res["win_condition"], "turns", res["turns"])
    R = d["rounds"]
    for r in RS + (len(R) - 1,):
        if r >= len(R): continue
        line = ["r%-4d" % r]
        for tag, tm in (("U", us), ("T", th)):
            x = R[r][tm]; k = x["kinds"]
            line.append("%s col%6d st%5d V%5d am%4d %s hp%3d" % (tag, x["titanium_collected"], x["titanium"], x["voltium_collected"], x["ammo"],
                        " ".join("%s%d" % (b, k.get(a, 0)) for a, b in K if k.get(a, 0)), x["core_hp"]))
        print(" | ".join(line))
    ev = d["events"]
    spawns = [e[0] for e in ev if e[1] == "place" and e[3] == us and e[4] == "builder_bot"]
    print("  our builder spawns:", spawns)
    tsp = [e[0] for e in ev if e[1] == "place" and e[3] == th and e[4] == "builder_bot"]
    print("  their builder spawns:", tsp)
    hp = [row["r"] for row in R if row[us]["core_hp"] < 500]
    print("  our core first dmg:", hp[:1], "their core first dmg:", [row["r"] for row in R if row[th]["core_hp"] < 500][:1])
    tur = [(e[0], e[4], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == us and e[4] in ("sentinel", "gunner", "launcher", "spike", "barrier", "mine")]
    print("  our defences:", tur[:40], ("... +%d" % (len(tur) - 40)) if len(tur) > 40 else "")
