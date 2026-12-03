import json,collections,statistics as st,sys
rows=json.load(open('early_rows.json'))
def med(v):
    v=[x for x in v if x is not None]; return round(st.median(v),1) if v else '-'
for mp in ('fano','tjorn'):
    print('==',mp)
    T=collections.defaultdict(list)
    for r in rows:
        if r['map']==mp: T[r['team']+(' *US*' if r['team'].startswith('meow') else '')].append(r)
    print('%-18s %3s %4s | h20 h40 h80 | b20 b40 b80 | s20 s40 s80 | ti20 ti40 ti80 | fc  c80 c150 c300 | spk<=80 own<=2 enemy<=3 | hdie80 first-death(r,killer,rebuild)'%('team','n','win%'))
    for t,L in sorted(T.items(), key=lambda kv:-len(kv[1])):
        sp=[s for r in L for s in r['spk']]
        hd=[r['hd1'] for r in L if r['hd1'] and r['hd1'][0]<=150]
        kc=collections.Counter(h[2] for h in hd)
        print('%-18s %3d %4.0f | %s %s %s | %s %s %s | %s %s %s | %s %s %s | %s %s %s %s | %5.1f %5.1f %5.1f | %4.1f %s reb %s'%(t,len(L),100*sum(r['win'] for r in L)/len(L),
          *[med([r[k] for r in L]) for k in ('h20','h40','h80','b20','b40','b80','s20','s40','s80','ti20','ti40','ti80','fc','c80','c150','c300')],
          len(sp)/len(L), sum(1 for s in sp if s[2]<=2)/len(L), sum(1 for s in sp if s[3]<=3)/len(L),
          sum(r['hdeaths80'] for r in L)/len(L), dict(kc), med([h[3] for h in hd])))
