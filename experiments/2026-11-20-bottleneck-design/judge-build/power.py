"""Binomial operating characteristics of the designs' one-pass (S1) predictions. Pure arithmetic, no games."""
from math import comb
def cdf(k,n,p): return sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(0,k+1))
def ge(k,n,p): return 1-cdf(k-1,n,p)
rows=[
 ("KEEP 140-by-r80 near weak",16,38/80,11,8,0.70),
 ("KEEP GO weak four",24,60/120,15,12,0.65),
 ("KEEP PLACE weak four",24,30/120,8,6,0.40),
 ("KEEP early cut<=16r near weak (lower is better)",16,17/80,None,None,None),
 ("BREAK wins Lorem+BigO",12,19/60,6,4,0.55),
 ("PSW weak-four wins",24,23/120,8,5,0.35),
 ("PSW GO touched weak (~18)",18,34/90,10,7,0.58),
 ("NONREG 5m+Lev wins (stop if <=7)",12,48/60,9,7,None),
]
for name,n,p0,pred,fal,p1 in rows:
    if pred is None:
        print("%s n=%d p0=%.3f: P(X>=3|p0)=%.3f P(X<=1|p0)=%.3f"%(name,n,p0,ge(3,n,p0),cdf(1,n,p0)))
        continue
    s="%s n=%d p0=%.3f: P(pred met|baseline)=%.3f P(falsified|baseline)=%.3f"%(name,n,p0,ge(pred,n,p0),cdf(fal,n,p0))
    if p1: s+=" | if true p1=%.2f: P(pred met)=%.3f P(falsified)=%.3f"%(p1,ge(pred,n,p1),cdf(fal,n,p1))
    print(s)
