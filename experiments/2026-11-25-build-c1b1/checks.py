"""The (마) misfire checks of docs/selection-argument-8.md 3.1 on the local reruns of the C1/B1 fire games, mechanically,
with the arg8-cf measuring code unchanged (experiments/2026-11-25-arg8-cf/m_hold.py, m_ring.py; definitions in its
README 3.1, 3.2). The fires are the decision-log lines of the arm's own method read from the replay (as
experiments/2026-11-25-arg8-material/fires.py), the bot log is the run's stderr (V3LOG).
  python3 -I experiments/2026-11-25-build-c1b1/checks.py TAG --arm hold|ring [--replay NAME]
TAG = the run tag of rungames.py (WORK/<gid>/<TAG>.err and <TAG>.replay26); TAG "armlog" reads the arg8-cf diagnostic
reruns (armlog.err, with the replay local.replay26 = the server game). Output JSON per game in checks/<TAG>_<arm>/ and a
summary on stdout."""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-cf"))
import common  # noqa
import dl_decode  # noqa
from lib import track, parse_log  # noqa
import m_hold, m_ring  # noqa

METHOD = {"hold": ("line.heal", "harvester_hold"), "ring": ("chain.plan", "ring")}
PARAMS = os.path.join(common.ROOT, "bots", "v15", "params.py")


def main():
    tag = sys.argv[1]
    arm = sys.argv[sys.argv.index("--arm") + 1]
    rp = "local" if tag == "armlog" else tag
    out = os.path.join(HERE, "checks", "%s_%s" % (tag, arm)); os.makedirs(out, exist_ok=True)
    print("$ python3 -I experiments/2026-11-25-build-c1b1/checks.py %s --arm %s" % (tag, arm))
    gs, _ = common.load()
    tot = collections.Counter()
    items = []
    for g in sorted(gs, key=lambda g: g["gid"]):
        W = os.path.join(common.WORK, g["gid"])
        if g["arm"] != arm or g["holdout"] or not os.path.isfile(os.path.join(W, tag + ".err")):
            continue
        loc = os.path.join(W, rp + ".replay26")
        d = dl_decode.read(loc, PARAMS, g["seat"])
        fires = [[r["turn"], r["unit"], r["id"], [r["x"], r["y"]], r["chosen"]] for r in
                 sorted(d["lines"], key=lambda r: (r["turn"], r["id"])) if (r["decision"], r["method"]) == METHOD[arm]]
        ga = track(loc, g["seat"])
        log = parse_log(os.path.join(W, tag + ".err"))
        res = (m_hold if arm == "hold" else m_ring).analyze(ga, g["seat"], fires, log, {})
        res["result"] = ga.result
        json.dump(res, open(os.path.join(out, g["gid"] + ".json"), "w"), indent=1, default=str)
        name = "%s %s %s" % (g["team"][:8], g["map"], g["seat"])
        if arm == "hold":
            for e in res["takes"]:
                tot["takes"] += 1
                tot["chk1_fail"] += not e["chk1_spike_adjacent"]
                tot["chk2_fail"] += e["chk2_two_or_more_true"]
                c3 = e["chk3_heal_in_time"].split(" ")[0]
                tot["chk3_" + c3] += 1
                tot["chk3_stand_cheb1"] += e.get("chk3_stand_cheb_ge2") is False
                tot["chk4_fail"] += bool(e["chk4_misfire"])
                if c3 == "no" or e["chk4_misfire"]:
                    items.append("%s take r%d %s H%s m=%s chk3=%s chk4=%s end=%s" % (name, e["r"], e["unit"], e["H"], (e["log_take"] or {}).get("m"),
                                 c3, e["chk4_misfire"], e["end"]))
            for k in res["keeps"]:
                tot["keeps"] += 1
                if k.get("H_alive") is False:
                    tot["keeps_after_H_gone"] += 1
                    items.append("%s keep r%d %s alert%s H%s H gone" % (name, k["r"], k["unit"], k["alert_tile"], k["H"]))
        else:
            for e in res["fires"]:
                tot["fires"] += 1
                tot["chk1_not_team_first_plan"] += not e["chk1_is_first_titanium_plan_ore"]
                tot["chk1_not_first_harvester_tile"] += not e["chk1_is_first_titanium_harvester_tile"]
                tot["refires"] += bool(e["refire"])
                tot["chk2_fail"] += bool(sum(e["chk2_enemy_spike_adjacent_true"]))
                tot["chk3_fail"] += bool(e["chk3_misfire"])
                tot["chk3_exempt"] += bool(e["chk3_exempt_builder_lost_or_attacked"]) and bool(e["chk3_planned_tiles_still_free_at_window_end"])
                tot["chk4_trapped"] += bool(e["chk4_trapped"])
                items.append("%s r%d ore%s first_plan=%s first_harv=%s refire=%s built %d/%d complete=%s chk3_fail=%s free_end=%s" % (
                    name, e["r"], e["ore"], e["chk1_is_first_titanium_plan_ore"], e["chk1_is_first_titanium_harvester_tile"], e["refire"],
                    e["k_built_in_60"], e["k_planned"], e["ring_complete_round"], e["chk3_misfire"], e["chk3_planned_tiles_still_free_at_window_end"]))
    for it in items:
        print(" ", it)
    print("summary", json.dumps(dict(sorted(tot.items()))))


if __name__ == "__main__":
    main()
