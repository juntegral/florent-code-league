"""CPU of the arms vs the base on the C1/B1 fire games (local reruns vs the record puppet, --tle 10): per game, our seat's
max exec time of one unit turn (tools/replay/decode.py result.max_exec_us) and timed-out turns, for the base (up15/ship3d,
tag basecpu), the old arm (up15/ship3d_hold|ring, tag oldcpu) and the fixed arm (this build, tag fixcpu). All three run
in this session at 2 games at a time (run_basecpu.log, run_fixcpu.log).
  python3 -I experiments/2026-11-25-build-c1b1/cpu.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa
import decode  # noqa

print("$ python3 -I experiments/2026-11-25-build-c1b1/cpu.py")
gs, _ = common.load()
rows = []
for g in sorted(gs, key=lambda g: g["gid"]):
    W = os.path.join(common.WORK, g["gid"])
    if g["arm"] not in ("hold", "ring") or g["holdout"] or not os.path.isfile(os.path.join(W, "fixcpu.replay26")):
        continue
    r = {"g": "%s %-8s %-8s %s" % (g["arm"], g["team"][:8], g["map"], g["seat"])}
    for tag in ("basecpu", "oldcpu", "fixcpu"):
        res = decode.decode(os.path.join(W, tag + ".replay26"))["result"]
        r[tag] = (res["max_exec_us"][g["seat"]], res["tle_turns"][g["seat"]], res.get("turns") or res.get("rounds"))
    rows.append(r)
print("%-30s %22s %22s %22s" % ("game", "base us/tle/turns", "old arm", "fixed arm"))
for r in sorted(rows, key=lambda r: -(r["fixcpu"][2] or 0)):
    print("%-30s %22s %22s %22s" % (r["g"], r["basecpu"], r["oldcpu"], r["fixcpu"]))
for arm in ("hold", "ring"):
    rs = [r for r in rows if r["g"].startswith(arm)]
    print(arm, "max us base %d old %d fixed %d; timed-out turns base %d old %d fixed %d" % tuple(
        [max(r[t][0] for r in rs) for t in ("basecpu", "oldcpu", "fixcpu")] + [sum(r[t][1] for r in rs) for t in ("basecpu", "oldcpu", "fixcpu")]))
