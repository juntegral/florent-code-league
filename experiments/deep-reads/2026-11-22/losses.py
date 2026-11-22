#!/usr/bin/env python3
"""Our (team B) building losses with the EMPEROR shooter that fired at the tile that round. Usage: python3 -I losses.py ARM GAME [maxround]"""
import json,sys
arm,g=sys.argv[1],int(sys.argv[2]); mx=int(sys.argv[3]) if len(sys.argv)>3 else 120
f=json.load(open(f"flow/{arm}_{g}.json"))
fires={}
for e in f["events"]:
    if e[1]=="fire" and e[2]=="A": fires.setdefault((e[0],e[6],e[7]),[]).append((e[3],e[4],e[5]))
for e in f["events"]:
    if e[1]=="remove" and e[3]=="B" and e[0]<=mx and e[4]!="conveyor":
        print("r%d lost %s (%d,%d) shooter %s"%(e[0],e[4],e[5],e[6],fires.get((e[0],e[5],e[6]),"?")[:2]))
nconv=[e[0] for e in f["events"] if e[1]=="remove" and e[3]=="B" and e[4]=="conveyor"]
print("conveyors lost:",len(nconv),"first rounds",nconv[:8])
