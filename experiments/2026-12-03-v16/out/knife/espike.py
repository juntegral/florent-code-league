"""Small maps: enemy spikes placed r<=150 within Chebyshev 1 of a team's harvester (alive at placement) -- how the team
answers: lifetime of the spike, how it ended (killed with our spike adjacent / killed with our builder adjacent and no
spike / killed other / removed (self-destroyed) / alive at r300), # own spikes placed adjacent to it, rounds until first
own adjacent spike, and whether the harvester tile had an own harvester again by r+60. python3 -I espike.py > espike.txt"""
import sys,collections,statistics as st; sys.path.insert(0,'.'); from inv import games, Game
def cheb(a,b): return max(abs(a[0]-b[0]),abs(a[1]-b[1]))
res=collections.defaultdict(list)
for g in games():
    if g['map'] not in ('fano','tjorn'): continue
    G=Game(g['path']); n=len(G.d['rounds'])-1
    ev=G.d['events']
    pl=[e for e in ev if e[1]=='place']
    rm={e[2]:e for e in ev if e[1]=='remove'}
    for e in pl:
        if e[4]!='spike' or e[0]>150: continue
        atk=e[3]; side='B' if atk=='A' else 'A'; p=(e[5],e[6]); r0=e[0]
        hv=[(x,y) for i,(hp,d,x,y) in G._snap[r0].items() if G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='harvester' and cheb((x,y),p)<=1]
        if not hv: continue
        x=rm.get(e[2]); end=x[0] if x else None
        how='alive'
        if x:
            if G.removed_hp.get((end,e[2]),1)>0: how='removed'
            else:
                s=G._snap[max(end-1,0)]
                adj_sp=any(G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='spike' and cheb((xx,yy),p)<=1 for i,(hp,d,xx,yy) in s.items())
                adj_b=any(G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='builder_bot' and cheb((xx,yy),p)<=1 for i,(hp,d,xx,yy) in s.items())
                how='k_spike' if adj_sp else 'k_bot' if adj_b else 'k_other'
        own=[f for f in pl if f[3]==side and f[4]=='spike' and f[0]>=r0 and (end is None or f[0]<=end) and cheb((f[5],f[6]),p)<=1]
        t1=(own[0][0]-r0) if own else None
        reh=any(f[3]==side and f[4]=='harvester' and (f[5],f[6]) in hv and r0<f[0]<=r0+60 for f in pl) or \
            any(G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='harvester' and (xx,yy) in hv for i,(hp,d,xx,yy) in G._snap[min(r0+60,n)].items())
        life=(end if end else n)-r0
        res[(g['map'],g[side][:12])].append((how,life,len(own),t1,reh,g['mid'],g['gn'],r0,p))
print('team answering an enemy spike beside its harvester (r<=150)')
for (mp,t),L in sorted(res.items()):
    c=collections.Counter(x[0] for x in L)
    print('%-6s %-13s n=%3d end %s  life med %5.1f  own adj spikes/ea %.2f  first own adj spike med %s  harvester there at +60: %d%%'%(mp,t,len(L),dict(c),
          st.median(x[1] for x in L),sum(x[2] for x in L)/len(L),st.median([x[3] for x in L if x[3] is not None] or [-1]),100*sum(x[4] for x in L)//len(L)))
    if t.startswith('meow'):
        for x in L: print('     ',x)
