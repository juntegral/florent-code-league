"""CPU of the hold arms on the 14 hold fire games (local reruns vs the record puppet, --tle 10): our seat's max exec time
of one unit turn and timed-out turns (tools/replay/decode.py result), for the base (c1b1's tag basecpu = up15/ship3d,
run in that session one game at a time), C1 (tag c1h, this build's tree with line.hold True) and C1n (tag c1n, "chain"),
the last two run in this session at 2 games at a time (run_hold_c1h.log, run_hold_c1n.log), and C1n again alone on the
two games of its highest turns in a first run (tag c1ncpu, run_hold_c1ncpu.log).
  python3 -I experiments/2026-11-25-build-c1n-e3/cpu_hold.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa
import decode  # noqa

print("$ python3 -I experiments/2026-11-25-build-c1n-e3/cpu_hold.py")
gs, _ = common.load()
T = ("basecpu", "c1h", "c1n", "c1ncpu")
rows = []
for g in sorted(gs, key=lambda g: g["gid"]):
    W = os.path.join(common.WORK, g["gid"])
    if g["arm"] != "hold" or g["holdout"] or not os.path.isfile(os.path.join(W, "c1n.replay26")):
        continue
    r = {"g": "%-8s %-8s %s" % (g["team"][:8], g["map"], g["seat"])}
    for tag in T:
        if not os.path.isfile(os.path.join(W, tag + ".replay26")):
            r[tag] = ("-", "-", "-")
            continue
        res = decode.decode(os.path.join(W, tag + ".replay26"))["result"]
        r[tag] = (res["max_exec_us"][g["seat"]], res["tle_turns"][g["seat"]], res.get("turns") or res.get("rounds"))
    rows.append(r)
print("%-22s %20s %20s %20s %20s" % ("game", "base us/tle/turns", "C1 (c1h)", "C1n (c1n)", "C1n alone (c1ncpu)"))
for r in rows:
    print("%-22s %20s %20s %20s %20s" % (r["g"], r["basecpu"], r["c1h"], r["c1n"], r["c1ncpu"]))
print("max us base %d C1 %d C1n %d; timed-out turns base %d C1 %d C1n %d" % tuple(
    [max(r[t][0] for r in rows) for t in T[:3]] + [sum(r[t][1] for r in rows) for t in T[:3]]))
