"""per team: enemy mines laid, own builders killed by mines, own builder attacks on live enemy mine tiles.
usage: mines.py WORKDIR   (needs WORKDIR/table.json from table.py and WORKDIR/dec/*.json)"""
import json,glob,os,collections,sys
S=sys.argv[1]
rows=json.load(open(S+"/table.json")); key={(r['k'],r['side']):r for r in rows}
agg=collections.defaultdict(lambda:[0,0,0,0])
for f in glob.glob(S+"/dec/*.json"):
    k=os.path.basename(f)[:-5]; kk=k[:8]+'_'+k[-1]
    if (kk,'A') not in key: continue
    g=json.load(open(f)); life={l['id']:l for l in g['lifetimes']}
    laid=collections.Counter(l['team'] for l in g['lifetimes'] if l['kind']=='mine')
    vict=collections.Counter(life[e[3]]['team'] for e in g['events'] if e[1]=='mine' and e[3] in life)
    for s in 'AB':
        o='B' if s=='A' else 'A'; a=agg[key[(kk,s)]['me']]; a[0]+=1; a[1]+=laid[o]; a[2]+=vict[s]
        mp={}
        for l in g['lifetimes']:
            if l['kind']=='mine' and l['team']==o: mp.setdefault((l['x'],l['y']),[]).append((l['born'],l['died'] if l['died'] is not None else 10**9))
        for e in g['events']:
            if e[1]=='attack' and e[3]==s and any(b<=e[0]<=d for b,d in mp.get((e[6],e[7]),[])): a[3]+=1
print("team games enemy_mines_laid own_builders_killed_by_mines per_mine attacks_on_enemy_mine_tiles")
for t,a in sorted(agg.items(),key=lambda x:-x[1][0]): print(f"{t:24s} {a[0]:3d} {a[1]:5d} {a[2]:4d} {a[2]/max(1,a[1]):.2f} {a[3]}")
