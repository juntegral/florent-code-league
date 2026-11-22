#!/usr/bin/env python3
"""First divergence between arms on the same map (our seat is B in every game; the opponent is pinned).
  python3 -I armdiff.py   -> armdiff.json + printed lines. Reuses keyed/first_div from experiments/2026-11-22-switch-diag/action_diff.py."""
import json, os, sys, collections
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..",".."))
sys.path.insert(0,os.path.join(ROOT,"tools","replay")); sys.path.insert(0,os.path.join(ROOT,"experiments","2026-11-22-switch-diag"))
import branch, action_diff as AD
SCR=os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
M={"B":"9b439a18-02e8-438c-9299-839da5ee45cb","A":"679ade93-9aee-4d56-848c-3614052cab04","C":"72c9999d-1ed1-4d28-a410-9cab1bd91384"}
MAPS=["heimaey","tjorn","senja","dovre","hallands"]
EMP="8b5932b1-007f-483e-94e8-a2692f4b8207"
def fm(c,o,r,n=5):
    a,b=c.get(r,collections.Counter()),o.get(r,collections.Counter())
    x=sorted((a-b).elements(),key=str); y=sorted((b-a).elements(),key=str)
    return {"first_arm_only":[AD.fmt(i) for i in x[:n]],"B_only":[AD.fmt(i) for i in y[:n]],"n":[len(x),len(y)]}
res={}
for g in range(1,6):
    sc={}
    for arm in "ABC":
        p=f"{SCR}/replays/{M[arm]}_game_{g}.replay26"
        if os.path.exists(p): sc[arm]=branch.build_script(p,MAPS[g-1],EMP)
    kb_us=AD.keyed(sc["B"],"B"); kb_op=AD.keyed(sc["B"],"A")
    for arm in "AC":
        if arm not in sc: continue
        ku=AD.keyed(sc[arm],"B"); ko=AD.keyed(sc[arm],"A")
        du=AD.first_div(ku,kb_us); do=AD.first_div(ko,kb_op)
        do_after=AD.first_div(ko,kb_op,du) if du is not None else None
        row={"map":MAPS[g-1],"arm":arm,"d_us":du,"d_emp_first":do,"d_emp_after_us":do_after,
             "us_what":fm(ku,kb_us,du) if du is not None else None,
             "emp_what_first":fm(ko,kb_op,do) if do is not None else None,
             "emp_what_after":fm(ko,kb_op,do_after) if do_after is not None else None}
        res[f"{arm}_{g}"]=row
        print(arm,MAPS[g-1],"our div",du,"| emp first div",do,"| emp div at/after ours",do_after,flush=True)
        print("   us :",row["us_what"]); print("   emp:",row["emp_what_after"] or row["emp_what_first"],flush=True)
json.dump(res,open("armdiff.json","w"),indent=1)
