"""Small maps: for each team's first voltium harvester, own spikes already within Chebyshev 2 of it when placed,
enemy spike within 1 of it within 15 rounds, and whether it was killed by r40. python3 -I voltguard.py > voltguard.txt"""
import sys,collections,statistics as st; sys.path.insert(0,'.'); from inv import games, Game
def cheb(a,b): return max(abs(a[0]-b[0]),abs(a[1]-b[1]))
res=collections.defaultdict(list)
for g in games():
    if g['map'] not in ('fano','tjorn'): continue
    G=Game(g['path']); rows=G.d['header']['rows']; ev=G.d['events']
    rm={e[2]:e for e in ev if e[1]=='remove'}
    for side in 'AB':
        hs=[e for e in ev if e[1]=='place' and e[4]=='harvester' and e[3]==side and rows[e[6]][e[5]]=='4']
        if not hs: continue
        f=hs[0]; p=(f[5],f[6]); r0=f[0]
        guard=sum(1 for i,(hp,d,x,y) in G._snap[r0].items() if G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='spike' and cheb((x,y),p)<=2)
        esp=any(e[1]=='place' and e[4]=='spike' and e[3]!=side and r0<=e[0]<=r0+15 and cheb((e[5],e[6]),p)<=1 for e in ev)
        x=rm.get(f[2]); k40= bool(x and x[0]<=r0+35 and G.removed_hp.get((x[0],f[2]),1)<=0)
        res[(g['map'],g[side][:12])].append((r0,guard,esp,k40))
for (mp,t),L in sorted(res.items()):
    early=[x for x in L if x[0]<=20]
    if not early: continue
    print('%-6s %-13s first volt harvester r<=20: n=%2d  own spikes within 2 at placement med %.1f  enemy spike beside within 15r %2d%%  killed within 35r %2d%%'%(mp,t,len(early),
       st.median(x[1] for x in early),100*sum(x[2] for x in early)//len(early),100*sum(x[3] for x in early)//len(early)))
