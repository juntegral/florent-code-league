"""Small maps: per team, kind of first harvester (Ti/Volt), round, killed before r40?, round of first Ti harvester,
first voltium harvester round. python3 -I first_hv.py > first_hv.txt"""
import sys,collections,statistics as st; sys.path.insert(0,'.'); from inv import games, Game
res=collections.defaultdict(list)
for g in games():
    if g['map'] not in ('fano','tjorn'): continue
    G=Game(g['path']); rows=G.d['header']['rows']
    pl=[e for e in G.d['events'] if e[1]=='place' and e[4]=='harvester']
    rm={e[2]:e for e in G.d['events'] if e[1]=='remove'}
    for side in 'AB':
        hs=[e for e in pl if e[3]==side]
        if not hs: res[(g['map'],g[side][:12])].append(None); continue
        f=hs[0]; kind='V' if rows[f[6]][f[5]]=='4' else 'T'
        x=rm.get(f[2]); died=x[0] if x and G.removed_hp.get((x[0],f[2]),1)<=0 else None
        ti=next((e[0] for e in hs if rows[e[6]][e[5]]=='2'),None)
        vo=next((e[0] for e in hs if rows[e[6]][e[5]]=='4'),None)
        res[(g['map'],g[side][:12])].append((kind,f[0],died,ti,vo))
for (mp,t),L in sorted(res.items()):
    L2=[x for x in L if x]
    fv=sum(1 for x in L2 if x[0]=='V'); d40=sum(1 for x in L2 if x[2] and x[2]<=40)
    print('%-6s %-13s n=%2d firstVolt %2d/%-2d firstDiedBy40 %2d  firstTi med r%s  firstVolt med r%s (none %d)'%(mp,t,len(L),fv,len(L2),d40,
          st.median([x[3] for x in L2 if x[3]] or [0]),st.median([x[4] for x in L2 if x[4]] or [0]),sum(1 for x in L2 if not x[4])))
