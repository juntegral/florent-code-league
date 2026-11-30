import json,sys,collections
arms=set(sys.argv[1].split(","))
agg=collections.defaultdict(list); bad=0
for f in sys.argv[2:]:
    for l in open(f):
        r=json.loads(l)
        for us in "AB":
            th="B" if us=="A" else "A"
            if r[us] in arms and r[th] not in arms:
                agg[(r["map"],r[us],r[th])].append(("W" if r["winner"]==us else "L")+us+"s"+r["seed"]+":%d/%d"%(r["ti"+us],r["ti"+th])+("" if r["cond"].startswith("tita") else "c%d"%r["turns"]))
        if r.get("tb") or sum(r["err"].values()) or r.get("tle") or sum(r["over10"].values()) or r.get("exit"): bad+=1; print("BAD",r["map"],r["seed"],r["A"],r["B"],r.get("tb"),r["err"],r.get("tle"),r["over10"])
for k,v in sorted(agg.items()):
    print("%-9s %-6s v %-6s %d/%d  %s"%(k[0],k[1],k[2],sum(x[0]=="W" for x in v),len(v)," ".join(v)))
print("bad",bad)
