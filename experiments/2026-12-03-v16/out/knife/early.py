"""Early-game (r0-80) economy/spike profile per team on small maps (fano, tjorn).
python3 -I early.py [MAPS] > early.txt"""
import sys,collections,statistics
sys.path.insert(0,'.'); from inv import games, Game
MAPS=(sys.argv[1] if len(sys.argv)>1 else 'fano,tjorn').split(',')
def cheb(a,b): return max(abs(a[0]-b[0]),abs(a[1]-b[1]))
def coredist(p,c): # Chebyshev from tile to 2x2 core block at c
    return max(max(c[0]-p[0],0,p[0]-c[0]-1),max(c[1]-p[1],0,p[1]-c[1]-1))
def alive(G,r,side,kind):
    return [i for i in G._snap[r] if G.life.get(i,{}).get('team')==side and G.life[i]['kind']==kind]
def prof(G,side):
    H=G.d['header']; core={c['team'].upper():tuple(c['pos']) for c in H['cores']}
    oth='B' if side=='A' else 'A'; R=G.d['rounds']; n=len(R)-1
    o={}
    for r in (20,40,80):
        rr=min(r,n)
        o['h%d'%r]=len(alive(G,rr,side,'harvester')); o['b%d'%r]=len(alive(G,rr,side,'builder_bot'))
        o['s%d'%r]=len(alive(G,rr,side,'spike'))
        o['ti%d'%r]=R[rr][side]['titanium']
    for r in (80,150,300): o['c%d'%r]=R[min(r,n)][side]['titanium_collected'] if r<=n else None
    # first collection round
    o['fc']=next((r for r in range(n+1) if R[r][side]['titanium_collected']>0),None)
    pl={};rm={}
    for e in G.d['events']:
        if e[1]=='place' and e[2] not in pl: pl[e[2]]=e
        if e[1]=='remove': rm[e[2]]=e
    sp=[];hv=[]
    for i,e in pl.items():
        if e[3]!=side or e[0]>80: continue
        p=(e[5],e[6])
        if e[4]=='spike': sp.append((e[0],p,coredist(p,core[side]),coredist(p,core[oth])))
        if e[4]=='harvester': hv.append((e[0],p))
    o['spk']=sorted(sp); o['hv']=sorted(hv)
    # first harvester (of side) killed, killer, rebuild
    deaths=[]
    for i,e in rm.items():
        if G.life.get(i,{}).get('team')==side and G.life[i]['kind']=='harvester' and G.removed_hp.get((e[0],i),1)<=0:
            deaths.append((e[0],(e[5],e[6])))
    deaths.sort()
    o['hdeaths80']=sum(1 for d in deaths if d[0]<=80)
    if deaths:
        r0,p=deaths[0]
        # killer guess: enemy spike within cheb 1 alive at r0-1
        snap=G._snap[max(r0-1,0)]
        k='other'
        for i,(hp,d,x,y) in snap.items():
            L=G.life.get(i,{})
            if L.get('team')==oth and L.get('kind')=='spike' and cheb((x,y),p)<=1: k='espike';break
        else:
            for i,(hp,d,x,y) in snap.items():
                L=G.life.get(i,{})
                if L.get('team')==oth and L.get('kind')=='builder_bot' and cheb((x,y),p)<=1: k='ebot';break
        reb=next((e2[0] for i2,e2 in pl.items() if e2[3]==side and e2[4]=='harvester' and (e2[5],e2[6])==p and e2[0]>r0),None)
        o['hd1']=(r0,p,k,(reb-r0) if reb else None)
    else: o['hd1']=None
    # enemy spikes within cheb 2 of own harvester positions by r80 and how they ended
    return o
if __name__=='__main__':
    rows=[]
    for g in games():
        if g['map'] not in MAPS: continue
        G=Game(g['path']); n=len(G.d['rounds'])-1
        for side in 'AB':
            name=g[side]; w=(g['win'] or '').upper()==side
            o=prof(G,side); o.update(team=name[:12],map=g['map'],src=g['src'],mid=g['mid'],gn=g['gn'],side=side,win=w,n=n)
            rows.append(o)
    import json; json.dump(rows,open('early_rows.json','w'),default=str)
    print('per game rows: early_rows.json')
