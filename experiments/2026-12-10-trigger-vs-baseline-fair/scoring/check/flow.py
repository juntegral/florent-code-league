import sys
ONLYTI=False
from h import *
DV={'east':(1,0),'west':(-1,0),'north':(0,-1),'south':(0,1)}
def flow(k,team,r):
    d=L(k); core=[c['pos'] for c in d['header']['cores'] if c['team']==team][0]
    cx,cy=core; foot={(cx+a,cy+b) for a in (0,1) for b in (0,1)}
    ents=alive(k,r)
    rows=d['header']['rows']
    b={}
    for e in ents:
        if e['kind'] in ('builder_bot','core'): continue
        b[(e['x'],e['y'])]=e
    def inlets_of(t,seen=None):
        # follow from receiver tile t (own conveyor/splitter) to set of inlets
        seen=seen or set(); out=set(); stack=[t]
        while stack:
            p=stack.pop()
            if p in seen: continue
            seen.add(p)
            e=b.get(p)
            if not e or e['team']!=team or e['kind'] not in('conveyor','splitter'): continue
            dirs=[e['dir']] if e['kind']=='conveyor' else [x for x in DV if DV[x]!=tuple(-v for v in DV[e['dir']])]
            for dd in dirs:
                q=(p[0]+DV[dd][0],p[1]+DV[dd][1])
                if q in foot: out.add(p)
                else: stack.append(q)
        return out
    load=collections.Counter(); nolink=[]; leak=[]; nh=0
    for (x,y),e in b.items():
        if e['team']!=team or e['kind']!='harvester': continue
        if ONLYTI and rows[y][x]!='2': continue
        nh+=1
        ins=set(); direct=False; enemy=False
        for dx,dy in DV.values():
            q=(x+dx,y+dy)
            if q in foot: direct=True; continue
            f=b.get(q)
            if f and f['kind'] in('conveyor','splitter'):
                if f['team']==team: ins|=inlets_of(q)
                else: enemy=True
        if direct: load['core-adj']+=1
        for i in ins: load[i]+=1
        if not ins and not direct: nolink.append((x,y))
        if enemy: leak.append((x,y))
    ring=[(cx+a,cy+bb) for a in range(-1,3) for bb in range(-1,3) if (cx+a,cy+bb) not in foot and (a in(0,1) or bb in(0,1))]
    free=[p for p in ring if p not in b and rows[p[1]][p[0]] not in '15']
    occ={p:(b[p]['team'],b[p]['kind']) for p in ring if p in b}
    return nh,dict(load),nolink,leak,free,occ
if __name__=='__main__':
    k,t=sys.argv[1],sys.argv[2]
    for r in map(int,sys.argv[3].split(',')):
        nh,load,nol,leak,free,occ=flow(k,t,r)
        tc=L(k)['rounds']
        rate=(tc[min(r+50,len(tc)-1)][t]['titanium_collected']-tc[r][t]['titanium_collected'])/ (min(r+50,len(tc)-1)-r)
        print(f'{k} {t} r{r}: Ti harv {nh}, per-inlet {sorted(load.items(),key=lambda x:-x[1])}, inlets {len(load)} cap {10*len([1 for x in load if x!="core-adj"])}, rate r..r+50 {rate:.1f}, nolink {nol}, enemy-adj {leak}, free side tiles {free}, side occ {occ}')
