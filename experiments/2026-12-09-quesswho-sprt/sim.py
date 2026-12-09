# Simulates his GSPRT (tools/sprtmath.py, copied) with independent games (worst case for pairing).
import random, math, sys
sys.path.insert(0,'.')
import sm
def run(p, elo1, R=400, maxp=3000):
    lo, hi = sm.bounds(0.05,0.05); acc=0; tot=0
    for r in range(R):
        rng=random.Random(1000*r+int(p*1000)+elo1); c=[0,0,0]; n=0
        while True:
            c[(rng.random()<p)+(rng.random()<p)]+=1; n+=1
            if n>=sm.MIN_PAIRS:
                l=sm.llr(c,0,elo1)
                if l>=hi: acc+=1; break
                if l<=lo: break
            if n>=maxp: break
        tot+=n
    return acc/R, tot/R
for elo1 in (14,35):
    for p in (0.5,0.52,0.55,0.6,0.7):
        a,n=run(p,elo1); print(f"elo1={elo1} p={p} elo={sm.elo(p):.0f} accept={a:.2f} mean_pairs={n:.0f} games={2*n:.0f}")
