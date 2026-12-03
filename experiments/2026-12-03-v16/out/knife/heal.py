"""Per team on small maps: builder heal actions on own spikes r0-100 (count, distinct healer-rounds/round avg),
max consecutive heal stalemate length (rounds with heals on the same spike while an enemy spike adjacent),
avg stock r20-80. python3 -I heal.py > heal.txt"""
import sys,collections,statistics as st; sys.path.insert(0,'.'); from inv import games, Game
MAPS=('fano','tjorn')
res=collections.defaultdict(list)
for g in games():
    if g['map'] not in MAPS: continue
    G=Game(g['path'])
    for side in 'AB':
        oth='B' if side=='A' else 'A'
        heals=[e for e in G.d['events'] if e[1]=='heal' and e[3]==side and e[0]<=100]
        sp=0; per=collections.Counter(); dur={}
        for e in heals:
            r=e[0]; tgt=(e[6],e[7]) if len(e)>7 else None
            # target kind
            k=None
            for i,(hp,d,x,y) in G._snap[r].items():
                if (x,y)==tgt and G.life.get(i,{}).get('team')==side and G.life[i]['kind']!='builder_bot': k=G.life[i]['kind'];break
            if k=='spike':
                sp+=1; per[r]+=1; dur.setdefault(tgt,set()).add(r)
        longest=max((max(v)-min(v)+1 for v in dur.values()),default=0)
        stock=st.mean(G.d['rounds'][r][side]['titanium'] for r in range(20,min(81,len(G.d['rounds']))))
        name=g[side][:12]+(' *US*' if g[side].startswith('meow') else '')
        res[(g['map'],name)].append((sp,len(per),longest,stock,g['mid'],g['gn'],side))
for (mp,t),L in sorted(res.items()):
    print('%-6s %-18s n=%2d spike-heals/100r med %5.1f  heal-rounds med %5.1f  longest heal span med %5.1f max %3d  stock r20-80 med %5.0f'%(mp,t,len(L),
      st.median(x[0] for x in L),st.median(x[1] for x in L),st.median(x[2] for x in L),max(x[2] for x in L),st.median(x[3] for x in L)))
    if 'US' in t:
        for x in L: print('      ',x)
