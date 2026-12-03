"""What each of our builders does r0-R on small maps: per builder count of rounds healing a spike / building spike /
building harvester / conveyor / mine / moving / standing. python3 -I busy.py R > busy.txt"""
import sys,collections; sys.path.insert(0,'.'); from inv import games, Game
R=int(sys.argv[1]) if len(sys.argv)>1 else 60
for g in games():
    if g['map'] not in ('fano','tjorn') or g['src']!='ours': continue
    G=Game(g['path']); side='A' if g['A'].startswith('meow') else 'B'
    kind_at={}
    acts=collections.defaultdict(collections.Counter)
    for e in G.d['events']:
        if e[0]>R: break
        if e[1]=='heal' and e[3]==side:
            tk='?'
            for i,(hp,d,x,y) in G._snap[e[0]].items():
                if (x,y)==(e[6],e[7]) and G.life.get(i,{}).get('kind')!='builder_bot': tk=G.life[i]['kind']
            acts[e[2]]['heal_'+tk]+=1
        if e[1]=='build_action' and e[3]==side:
            k='?'
            for i,(hp,d,x,y) in G._snap[e[0]].items():
                if (x,y)==(e[6],e[7]) and G.life.get(i,{}).get('kind')!='builder_bot': k=G.life[i]['kind']
            acts[e[2]]['build_'+k]+=1
    print(g['mid'],g['gn'],g['map'],side,'vs',g['B' if side=='A' else 'A'])
    for b,c in acts.items(): print('   bot',b,dict(c.most_common()))
