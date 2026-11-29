"""Rerun the log copy (pkg4log) of the v29 games whose first run diverged from the server game (determinism check of the log copy; 12.10 10 S1 asks the
log copy to play the server game). Usage: python3 -I rerun_log13.py GID_PREFIX [n]  -> prints first divergence of each rerun vs the server game and vs the pkg4 run."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run13 as R  # noqa: E402
common, branch = R.common, R.branch
gs, _ = common.load13("v29")
g = [g for g in gs if g["gid"].startswith(sys.argv[1])][0]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
work = os.path.join(R.WORK, "v29", g["gid"])
sc = branch.build_script(g["path"], g["map"], g["team_id"])
pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
print("$ python3 -I experiments/2026-11-27-arg13-material/rerun_log13.py %s %d" % (sys.argv[1], n))
for i in range(n):
    loc = os.path.join(work, "rerun%d_pkg4log.replay26" % i)
    p = R.run(g, "pkg4log", pr, loc)
    f = branch.fidelity(g["path"], loc)
    print("rerun %d: first divergence vs server %s (diff %s)" % (i, f["first_divergence"], (f["diff"] or [None])[0]))
