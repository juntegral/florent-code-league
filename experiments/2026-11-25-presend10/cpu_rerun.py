"""Alone, one game at a time (no other work of mine running): the games with the highest plain max exec us of runb10 (base Cookie SE fano,
fold EMPEROR Tung dovre, ring Erebus tjorn, relay Pantheon dovre), two runs each, upload-shaped folder, --tle 10. Prints our max us.
  python3 -I experiments/2026-11-25-presend10/cpu_rerun.py > experiments/2026-11-25-presend10/cpu_rerun.txt"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common
import branch, decode
UP10 = os.path.join(common.SCRATCH, "up10")
gs, _ = common.load9()
for arm, win, team, mp_ in (("base", "holdn", "Cookie SE", "fano"), ("fold", "fold", "EMPEROR Tung", "dovre"), ("ring", "ring", "Erebus", "tjorn"), ("relay", "holdn", "Pantheon", "dovre")):
    g = next(g for g in gs if g["arm"] == win and g["team"] == team and g["map"] == mp_)
    assert not g["holdout"] and g["map"] not in common.FORBID
    work = os.path.join(common.SCRATCH, "presend10", "cpu_" + arm); os.makedirs(work, exist_ok=True)
    pup = branch.write_puppet(branch.build_script(g["path"], g["map"], g["team_id"]), g["opp_side"], os.path.join(work, "opp"), mode="record")
    vals = []
    for k in range(2):
        ours = os.path.join(UP10, arm); a, b = (ours, pup) if g["seat"] == "A" else (pup, ours)
        loc = os.path.join(work, "r%d.replay26" % k)
        p = subprocess.run([common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc], cwd=common.ROOT, capture_output=True, text=True)
        if p.returncode: print("EXIT", p.returncode)
        vals.append(decode.decode(loc, False)["result"]["max_exec_us"][g["seat"]])
    print("%-6s %-13s %-8s seat %s: max us %s" % (arm, team, mp_, g["seat"], vals))
