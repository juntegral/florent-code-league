import gzip, json, sys
rows=[json.loads(l) for l in gzip.open(sys.argv[1],'rt')]
C3=[c for r in rows for c in r["res"]["c3"] if c["conn_t0"]]
# chain-cut time with H death and game end as censoring
obs=[]
for c in C3:
    end=c["n"]-1-c["t0"]
    cut=c["cut_t"]-c["t0"] if c["cut_t"] is not None else None
    dth=c["death"]-c["t0"] if c["death"] is not None else None
    if cut is not None and (dth is None or cut<dth): obs.append((cut,1))
    else: obs.append((dth if dth is not None else end,0))
S=1.0; out={}
for t in range(1,61):
    atrisk=sum(1 for x,e in obs if x>=t); ev=sum(1 for x,e in obs if x==t and e==1)
    if atrisk: S*=1-ev/atrisk
    out[t]=(round(S,3),atrisk)
for t in (1,4,5,6,9,10,15,20,30,60): print(t,out[t])
