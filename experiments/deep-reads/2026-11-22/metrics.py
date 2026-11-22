#!/usr/bin/env python3
"""Per-game metrics for the EMPEROR dissect games: connected harvesters per round (graphfeat), first harvester/sentinel/ammo rounds,
min core hp, first connection break. Usage: python3 -I metrics.py  -> metrics/<arm>_<g>.json"""
import json, os, sys
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..",".."))
sys.path.insert(0,os.path.join(ROOT,"tools","replay"))
import graphfeat as G
SCR=os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
M={"B":"9b439a18-02e8-438c-9299-839da5ee45cb","A":"679ade93-9aee-4d56-848c-3614052cab04","C":"72c9999d-1ed1-4d28-a410-9cab1bd91384"}
MAPS=["heimaey","tjorn","senja","dovre","hallands"]
os.makedirs("metrics",exist_ok=True)
for arm,mid in M.items():
    for g in range(1,6):
        p=f"{SCR}/replays/{mid}_game_{g}.replay26"
        if not os.path.exists(p): continue
        G.refuse_holdout(p,MAPS[g-1])
        conn={"A":[],"B":[]}; tot={"A":[],"B":[]}
        for st in G.iter_states(p):
            if st.r>300 and st.r%10: 
                for t in "AB": conn[t].append(conn[t][-1] if conn[t] else 0); tot[t].append(tot[t][-1] if tot[t] else 0)
                continue
            for t in "AB":
                f,_=G.flow_features(st,t); conn[t].append(f["connected_ti"]); tot[t].append(f["connected"])
        json.dump({"conn_ti":conn,"conn":tot},open(f"metrics/{arm}_{g}.json","w"))
        print(arm,g,MAPS[g-1],"conn_ti B@20,50,100,150,250:",[conn["B"][r] if r<len(conn["B"]) else None for r in (20,50,100,150,250)],"A:",[conn["A"][r] if r<len(conn["A"]) else None for r in (20,50,100,150,250)],flush=True)
