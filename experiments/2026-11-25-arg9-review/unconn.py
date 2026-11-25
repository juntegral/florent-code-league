import gzip, json, sys, collections, statistics
rows=[json.loads(l) for l in gzip.open(sys.argv[1],'rt')]
C3=[dict(c, version=r["version"], opp=r["opp"]) for r in rows for c in r["res"]["c3"]]
for lab,S in (("conn",[c for c in C3 if c["conn_t0"]]),("unconn",[c for c in C3 if not c["conn_t0"]])):
    t0=[c["t0"] for c in S]; rem=[c["n"]-1-c["t0"] for c in S]
    print(lab,len(S),"t0 med",statistics.median(t0),"t0>=n-30:",sum(1 for c in S if c["n"]-1-c["t0"]<=30),
      "t0 quartiles",statistics.quantiles(t0,n=4))
    pass
