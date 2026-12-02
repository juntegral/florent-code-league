"""Run a set of local games for v16 (or any bot folder) against opponents, both seats, at most P in parallel.
  python3 -I experiments/2026-12-02-v16/run_set.py US_DIR OUT_DIR MAPS_FILE OPP=DIR[,OPP=DIR...] [--seeds 1] [-P 4] [--maps N]
Prints one line per game: map seat opp seed W/L win_condition turns our_ti_collected their_ti_collected tb=<tracebacks>
and a summary per opponent. Results also go to OUT_DIR/results.txt. Replays: OUT_DIR/<name>.r26 (scratch, never commit)."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FC = "/home/user/florent-code-league/.venv/bin/fcode"
args = sys.argv[1:]
us, out, mapsf, opps = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2], args[3]
seeds, P, nmaps = [1], 4, None
if "--seeds" in args:
    seeds = [int(x) for x in args[args.index("--seeds") + 1].split(",")]
if "-P" in args:
    P = int(args[args.index("-P") + 1])
if "--maps" in args:
    nmaps = int(args[args.index("--maps") + 1])
os.makedirs(out, exist_ok=True)
maps = [l.strip() for l in open(mapsf) if l.strip()]
if nmaps:
    maps = maps[:nmaps]
opp = dict(o.split("=", 1) for o in opps.split(","))
jobs = [(m, s, o, sd) for m in maps for o in opp for s in "AB" for sd in seeds]


def one(j):
    m, seat, o, sd = j
    a, b = (us, opp[o]) if seat == "A" else (opp[o], us)
    n = "%s_%s_%s_%d" % (os.path.basename(m)[:-6], seat, o, sd)
    rp = os.path.join(out, n)
    with open(rp + ".json", "w") as fo, open(rp + ".err", "w") as fe:
        subprocess.run(["timeout", "1500", FC, "run", a, b, m, "--seed", str(sd), "--tle", "10", "--json", "--replay",
                        rp + ".r26"], stdout=fo, stderr=fe)
    err = open(rp + ".err").read()
    tb = err.count("Traceback") + err.count("V16ERR")
    tle = err.lower().count("time limit") + err.lower().count("tle")
    try:
        r = json.load(open(rp + ".json"))
    except Exception:
        return "%s FAIL tb=%d" % (n, tb)
    u, t = ("a", "b") if seat == "A" else ("b", "a")
    return "%s %s %s %d %d %d tb=%d tle=%d" % (n, "W" if r["winner"] == seat else "L", r["win_condition"], r["turns"],
                                               r[u + "_titanium_collected"], r[t + "_titanium_collected"], tb, tle)


res = []
with ThreadPoolExecutor(P) as ex:
    for line in ex.map(one, jobs):
        print(line, flush=True)
        res.append(line)
with open(os.path.join(out, "results.txt"), "a") as f:
    f.write("\n".join(res) + "\n")
for o in opp:
    w = sum(1 for l in res if ("_%s_" % o) in l and l.split()[1] == "W")
    n = sum(1 for l in res if ("_%s_" % o) in l)
    print("SUM %s %d-%d" % (o, w, n - w))
print("SUM all %d-%d tb=%d" % (sum(1 for l in res if l.split()[1] == "W"), sum(1 for l in res if l.split()[1] != "W"),
                               sum(int(l.split("tb=")[1].split()[0]) for l in res if "tb=" in l)))
