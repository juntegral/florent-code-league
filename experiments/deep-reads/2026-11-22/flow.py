#!/usr/bin/env python3
"""Flow tables for the 13 EMPEROR dissect games. Usage: python3 -I flow.py  (writes flow/<id>_<g>.json and prints tables)"""
import json, os, sys
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..",".."))
sys.path.insert(0,os.path.join(ROOT,"tools","replay"))
import decode
SCR=os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
M={"B":"9b439a18-02e8-438c-9299-839da5ee45cb","A":"679ade93-9aee-4d56-848c-3614052cab04","C":"72c9999d-1ed1-4d28-a410-9cab1bd91384"}
MAPS=["heimaey","tjorn","senja","dovre","hallands"]
os.makedirs("flow",exist_ok=True)
for arm,mid in M.items():
    for g in range(1,6):
        p=f"{SCR}/replays/{mid}_game_{g}.replay26"
        if not os.path.exists(p): continue
        d=decode.decode(p,with_entities=True)
        json.dump({"result":d["result"],"rounds":d["rounds"],"events":d["events"],"lifetimes":d["lifetimes"]},open(f"flow/{arm}_{g}.json","w"))
        r=d["result"]; print("==",arm,mid[:8],g,MAPS[g-1],"turns",r["turns"],r["winner"],r["win_condition"])
        for R in (20,50,100,150,250,len(d["rounds"])-1):
            if R>=len(d["rounds"]): continue
            row=d["rounds"][R]
            def f(t):
                x=row[t];k=x["kinds"]
                return f"ti={x['titanium']} col={x['titanium_collected']} vol={x['voltium']} bld={k.get('builder_bot',0)} har={k.get('harvester',0)} T[sp{k.get('spike',0)} sen{k.get('sentinel',0)} gun{k.get('gunner',0)} lau{k.get('launcher',0)}] core={x['core_hp']}"
            print(f" r{row['r']:>3} us(B): {f('B')} | EMP(A): {f('A')}")
