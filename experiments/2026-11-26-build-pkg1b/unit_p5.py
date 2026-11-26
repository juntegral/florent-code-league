"""Unit test of claim.ghost "core" on dec_claim (docs/build-pkg1b-2026-11-26.md): assign_greedy with a fake core.
  bots/v15's python needs fcode: run with .venv/bin/python -I? (-I drops the script dir, so the path is set from sys.argv below)
  .venv/bin/python experiments/2026-11-26-build-pkg1b/unit_p5.py"""
import os, sys, types
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import comms, dec_claim  # noqa: E402


def core(ghost, free_ore_dist=None):
    c = types.SimpleNamespace(ghost={}, last_ore={0: (0, 0), 1: (20, 20)}, stats={}, ring_named=True, contest_lock=True, eco=False,
                              cfg={"debug": {"log": False}}, workers={0: {"idle": 0, "born": 0, "id": 10}, 1: {"idle": 0, "born": 0, "id": 11}},
                              cp=types.SimpleNamespace(ghost=ghost, ring=False))
    return c


def ore(x, y):
    return {"x": x, "y": y, "kind": 0, "state": comms.ST_OPEN, "asg": comms.ASG_NONE}


ok = True
def check(name, cond):
    global ok
    ok &= bool(cond); print("%-60s %s" % (name, "ok" if cond else "FAIL"))

# 1 the nearest free worker (0) ended the ore: the other one gets it
c = core("core"); dec_claim.core_ended(c, 3, 3, 0, comms.R_DONE, 5)
e = ore(3, 3); free = [0, 1]; dec_claim.assign_greedy(c, None, 9, free, [e], [])
check("excluded nearest worker skipped, other free worker given", e["asg"] == 1 and c.stats.get("ghost_skip") == 1 and free == [0])
# 2 only the excluded worker is free: the ore stays open, nobody given
c = core("core"); dec_claim.core_ended(c, 3, 3, 0, comms.R_BLOCKED, 5)
e = ore(3, 3); free = [0]; dec_claim.assign_greedy(c, None, 9, free, [e], [])
check("only the excluded worker free: ore stays open", e["state"] == comms.ST_OPEN and free == [0])
# 3 another ore: no effect
n0 = c.stats.get("ghost_skip", 0)
e = ore(9, 9); free = [0, 1]; dec_claim.assign_greedy(c, None, 9, free, [e], [])
check("another ore: nearest worker 0 given, no new skip", e["asg"] == 0 and c.stats.get("ghost_skip", 0) == n0)
# 4 the number taken by a new builder is forgotten
c = core("core"); dec_claim.core_ended(c, 3, 3, 0, comms.R_DONE, 5); dec_claim.core_worker_new(c, 0, 20)
e = ore(3, 3); free = [0, 1]; dec_claim.assign_greedy(c, None, 21, free, [e], [])
check("number reused by a new builder: forgotten, worker 0 given", e["asg"] == 0 and c.ghost == {})
# 5 off: nothing recorded, base rule
c = core(False); dec_claim.core_ended(c, 3, 3, 0, comms.R_DONE, 5)
e = ore(3, 3); free = [0, 1]; dec_claim.assign_greedy(c, None, 9, free, [e], [])
check("off: nothing recorded, worker 0 given", c.ghost == {} and e["asg"] == 0)
# 6 the excluded worker is not the nearest: no skip counted, same as the base rule
c = core("core"); dec_claim.core_ended(c, 3, 3, 1, comms.R_DONE, 5)
e = ore(3, 3); free = [0, 1]; dec_claim.assign_greedy(c, None, 9, free, [e], [])
check("excluded worker not the nearest: no skip, base choice", e["asg"] == 0 and c.stats.get("ghost_skip", 0) == 0)
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
