#!/usr/bin/env python3
"""Timing table from flow/ and metrics/ (run flow.py and metrics.py first). Usage: python3 -I timing.py"""
import json
MAPS=["heimaey","tjorn","senja","dovre","hallands"]
out={}
for arm in "ABC":
    for g in range(1,6):
        try: f=json.load(open(f"flow/{arm}_{g}.json")); m=json.load(open(f"metrics/{arm}_{g}.json"))
        except OSError: continue
        ev=f["events"]; R=f["rounds"]
        def first(team,kind): 
            xs=[(e[0],e[5],e[6]) for e in ev if e[1]=="place" and e[3]==team and e[4]==kind]; return xs[:3]
        row={"map":MAPS[g-1]}
        for t,n in (("B","us"),("A","emp")):
            row[n+"_harv"]=first(t,"harvester")[:3]
            row[n+"_spike"]=first(t,"spike")[:2]
            row[n+"_sen"]=first(t,"sentinel")[:2]
            row[n+"_gun"]=first(t,"gunner")[:2]
            row[n+"_lau"]=first(t,"launcher")[:2]
            c=m["conn_ti"][t]; row[n+"_firstconn"]=next((i for i,v in enumerate(c) if v>0),None)
            pk=0;brk=None
            for i,v in enumerate(c):
                pk=max(pk,v)
                if v<pk and brk is None: brk=(i,pk,v)
            row[n+"_firstbreak"]=brk
            row[n+"_ammo24"]=next((x["r"] for x in R if x[t]["ammo"]>=24),None)
            row[n+"_coremin"]=min(x[t]["core_hp"] for x in R)
            row[n+"_firstdmg_core"]=next((x["r"] for x in R if x[t]["core_hp"]<500),None)
        row["first_fire_emp"]=next((e[0] for e in ev if e[1]=="fire" and e[2]=="A"),None)
        row["first_dmg_us"]=next((e[0] for e in ev if e[1]=="damage" and e[3]=="B"),None)
        row["first_dmg_emp"]=next((e[0] for e in ev if e[1]=="damage" and e[3]=="A"),None)
        out[f"{arm}_{g}"]=row
        print(f"{arm}_{g}",json.dumps(row))
json.dump(out,open("timing.json","w"),indent=0)
