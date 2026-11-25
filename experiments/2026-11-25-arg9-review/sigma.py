import gzip, json, sys, collections, statistics
rows=[json.loads(l) for l in gzip.open(sys.argv[1],'rt')]
C3=[]
for r in rows:
    for c in r["res"]["c3"]:
        C3.append(dict(c, opp=r["opp"], band=r["band"], version=r["version"], map=r.get("map")))
print("keys", sorted(C3[0].keys()))
def summ(S,name):
    yes=[c for c in S if c["conn_t0"] is True]
    T=[];cens=0
    for c in yes:
        ts=[]
        if c["cut_t"] is not None: ts.append(c["cut_t"]-c["t0"])
        if c["death"] is not None: ts.append(c["death"]-c["t0"])
        if ts: T.append(min(ts))
        else: T.append(c["n"]-1-c["t0"]); cens+=1
    # sum_{t>=1} R(t) where R(t)=P(T>=t)? use P(T>t) summed t=0.. = E[T]
    ET=sum(T)/len(T) if T else 0
    cnt=collections.Counter(T)
    print(name, "n_conn",len(yes),"of",len(S),"E[T]",round(ET,2),"median",statistics.median(T) if T else None,"cens",cens,"top",cnt.most_common(6))
    # harvester death before cut among connected
    hd=sum(1 for c in yes if c["death"] is not None and (c["cut_t"] is None or c["death"]<=c["cut_t"]))
    print("   death-first",hd)
    return ET,len(yes),len(S)
ET,ny,n=summ(C3,"all")
print("2.5*0.38*ET =",2.5*ny/n*ET)
summ([c for c in C3 if c["ore"]==2],"Ti")
summ([c for c in C3 if c["version"]=="v12"],"v12")
summ([c for c in C3 if c["version"]!="v12"],"not v12")
# maps
for m in sorted(set(c["map"] for c in C3 if c["map"])):
    S=[c for c in C3 if c["map"]==m]
    yes=sum(1 for c in S if c["conn_t0"] is True)
    print(m,len(S),yes)
