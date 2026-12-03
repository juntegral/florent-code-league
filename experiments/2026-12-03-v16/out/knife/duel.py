"""Spike duels on small maps (all enemy spikes r<=150 that had an own spike adjacent at some time): per answering team,
max own spikes adjacent at once, own heals on those spikes, enemy heals on the enemy spike, outcome and length.
python3 -I duel.py > duel.txt"""
import sys,collections,statistics as st; sys.path.insert(0,'.'); from inv import games, Game
def cheb(a,b): return max(abs(a[0]-b[0]),abs(a[1]-b[1]))
res=collections.defaultdict(list)
for g in games():
    if g['map'] not in ('fano','tjorn'): continue
    G=Game(g['path']); n=len(G.d['rounds'])-1; ev=G.d['events']
    rm={e[2]:e for e in ev if e[1]=='remove'}
    heals=collections.defaultdict(list)
    for e in ev:
        if e[1]=='heal': heals[(e[6],e[7])].append((e[0],e[3]))
    for e in ev:
        if e[1]!='place' or e[4]!='spike' or e[0]>150: continue
        atk=e[3]; side='B' if atk=='A' else 'A'; p=(e[5],e[6]); r0=e[0]
        x=rm.get(e[2]); end=x[0] if x else n
        mx=0; owns=set(); first=None
        for r in range(r0,min(end,n)+1,2):
            s=[(i,(xx,yy)) for i,(hp,d,xx,yy) in G._snap[r].items() if G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='spike' and cheb((xx,yy),p)<=1]
            if s and first is None: first=r
            mx=max(mx,len(s)); owns|=set(q for i,q in s)
        if not mx: continue
        killed= x is not None and G.removed_hp.get((end,e[2]),1)<=0
        eh=sum(1 for r,t in heals[p] if t==atk and first<=r<=end)
        oh=sum(1 for q in owns for r,t in heals[q] if t==side and first<=r<=end)
        res[(g['map'],g[side][:12])].append((mx,killed,end-first,oh,eh,g['mid'],g['gn'],first,p))
for (mp,t),L in sorted(res.items()):
    one=[x for x in L if x[0]==1]; two=[x for x in L if x[0]>=2]
    def s(LL): return 'n=%2d kill %3d%% len med %5.1f ownheal med %4.1f enemyheal med %4.1f'%(len(LL),100*sum(x[1] for x in LL)//max(1,len(LL)),st.median([x[2] for x in LL] or [0]),st.median([x[3] for x in LL] or [0]),st.median([x[4] for x in LL] or [0]))
    print('%-6s %-13s | 1 spike: %s | 2+ spikes: %s'%(mp,t,s(one),s(two)))
    if t.startswith('meow'):
        for x in L: print('     ',x)
