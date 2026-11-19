import json,subprocess,sys,collections,time,os
S=sys.argv[1]
TOP={"8b5932b1-007f-483e-94e8-a2692f4b8207":"WER","4691bd56-45c2-460c-a5a5-eb7563c594cb":"Merch","de8e7efa-3bf8-4552-86be-b67f462b6e99":"Cookie","3a7b78b8-5d79-4e55-94a3-7732fcaa4105":"ADuck","7419695b-3b8f-4a50-8cce-e545b086c670":"O(1)","78b72cb2-22c7-4e17-bd36-2883eb5a8524":"Flotte","9810ba35-66a9-4af3-9a2f-06651aef4109":"Erebus","ea0d33c8-ca2b-497a-9be0-1837379eab1e":"Coreflood","0bf8b248-8275-47c7-a4c3-4dd62ce8e93e":"Pantheon","00191498-aa36-4f5a-aafb-e432e57607e8":"Focal","bd5df261-fb0e-476e-920a-96ef88f7d441":"Torsko"}
allm={}
for tid,nm in list(TOP.items())[:8]:
    f=f"{S}/lists/{nm}.json"
    if not os.path.exists(f):
        out=subprocess.run(["fcode","match","list","--team",tid,"--limit","100","--json"],capture_output=True,text=True,timeout=120).stdout
        open(f,"w").write(out); time.sleep(1)
    try: d=json.load(open(f))
    except Exception as e: print("fail",nm,e); continue
    for m in d.get("matches",[]):
        if m["status"]=="complete": allm[m["id"]]=m
print(len(allm),"matches")
json.dump(allm,open(f"{S}/lists/all.json","w"))
ser=collections.defaultdict(lambda:[0,0,0,0]) # series W, L, games W, games L
for m in allm.values():
    a,b=m["teamAId"],m["teamBId"]
    if a in TOP and b in TOP:
        for x,y,sx,sy in ((a,b,m["scoreA"],m["scoreB"]),(b,a,m["scoreB"],m["scoreA"])):
            k=(TOP[x],TOP[y]); ser[k][2]+=sx; ser[k][3]+=sy
            if sx>sy: ser[k][0]+=1
            elif sy>sx: ser[k][1]+=1
names=list(TOP.values())
print("row beats col: seriesW-L (gamesW-L)")
print("%-9s"%""+"".join("%-16s"%n for n in names))
for x in names:
    print("%-9s"%x+"".join("%-16s"%(("%d-%d (%d-%d)"%tuple(ser[(x,y)])) if (x,y) in ser else "." ) for y in names))
vers=collections.defaultdict(set)
for m in allm.values():
    for s in "AB":
        if m[f"team{s}Id"] in TOP: vers[TOP[m[f"team{s}Id"]]].add(m[f"team{s}Version"])
print({k:sorted(v) for k,v in vers.items()})
ts=sorted(m["completedAt"] for m in allm.values()); print(ts[0],ts[-1])
