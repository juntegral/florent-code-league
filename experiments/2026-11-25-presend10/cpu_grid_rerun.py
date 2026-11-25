"""The two highest max-us games of the identity grids (rows_idrelay20: siege_drain hallands seat B; rows_idbase20: spike_raider dovre seat A),
rerun alone twice (--tle 0, soft_us 10^9, as the grid).  python3 -I experiments/2026-11-25-presend10/cpu_grid_rerun.py"""
import subprocess, sys, os
sys.path.insert(0, "tools/replay"); sys.path.insert(0, "experiments/2026-11-25-arg9-material")
import decode, common9 as common
S = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad"
for k in (1, 2):
    for ent, opp, seat, mp_ in (("id_relay20.py", "bots/_probe/siege_drain.py", "B", "hallands"), ("id_base20.py", "bots/_probe/spike_raider.py", "A", "dovre")):
        e = S + "/cand/v15/" + ent; loc = S + "/cpu_grid_%s.replay26" % seat
        a, b = (e, opp) if seat == "A" else (opp, e)
        p = subprocess.run([common.FCODE, "run", a, b, "maps/%s.map26" % mp_, "--seed", "1", "--tle", "0", "--json", "--replay", loc], cwd=common.ROOT, capture_output=True, text=True)
        if p.returncode: print("EXIT", p.returncode)
        print(ent, mp_, "seat", seat, "run", k, "max us", decode.decode(loc, False)["result"]["max_exec_us"][seat])
