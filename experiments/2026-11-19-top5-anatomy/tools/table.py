import json,glob,os,sys,collections
S=sys.argv[1]
names=json.load(open(f"{S}/names.json")); teams={}
for f in glob.glob('ops/features/*.json'):
    d=json.load(open(f)); teams[d['match_id']]=(d['teams']['A']['team_name'],d['teams']['A']['version'],d['teams']['B']['team_name'],d['teams']['B']['version'])
allm=json.load(open(f"{S}/lists/all.json"))
for f in glob.glob(f"{S}/info/*.json"):
    m=json.load(open(f))['match']; a=allm.get(m['id'],{})
    teams[m['id']]=(m['teamAName'],a.get('teamAVersion'),m['teamBName'],a.get('teamBVersion'))
rows=[]
for f in sorted(glob.glob(f"{S}/dec/*.json")):
    k=os.path.basename(f)[:-5]; mid=k[:36]
    if mid not in teams: continue
    g=json.load(open(f)); h=g['header']; cores={c['team']:c for c in h['cores']}
    ev=g['events']; life=g['lifetimes']
    for side in 'AB':
        opp='B' if side=='A' else 'A'
        def d(p,t):
            x,y=cores[t]['pos']; return ((p[0]-x-.5)**2+(p[1]-y-.5)**2)**.5
        x,y=cores[opp]['pos']; ct={(x,y),(x+1,y),(x,y+1),(x+1,y+1)}
        pl=[e for e in ev if e[1]=='place' and e[3]==side]
        def first(kind,cond=lambda e:True):
            for e in pl:
                if e[4]==kind and cond(e): return e[0]
            return None
        hits=collections.Counter()
        for e in ev:
            if e[1]=='fire' and e[2]==side and (e[6],e[7]) in ct: hits[e[3][:2]]+=1
            if e[1]=='attack' and e[3]==side and (e[6],e[7]) in ct: hits['bb']+=1
        jumps=0;j10=0
        for l in life:
            if l['kind']!='builder_bot' or l['team']!=side: continue
            px,py=l['x'],l['y']
            for r,xx,yy in l.get('path',[]):
                if abs(xx-px)+abs(yy-py)>1:
                    jumps+=1; j10+= r<=10
                px,py=xx,yy
        fwd=lambda e: d((e[5],e[6]),opp)<=8
        home=lambda e: d((e[5],e[6]),side)<=3.2
        rr=g['rounds']
        tm=teams[mid]; me=tm[0] if side=='A' else tm[2]; ver=tm[1] if side=='A' else tm[3]; op=tm[2] if side=='A' else tm[0]
        w=g['result']['winner']==side
        r100=rr[min(100,len(rr)-1)][side]
        rows.append(dict(k=k[:8]+'_'+k[-1],map=names.get(k),me=me,ver=ver,op=op,side=side,won=w,cond=g['result']['win_condition'][:8],T=g['result']['turns'],
            L1=first('launcher'),homeS10=sum(1 for e in pl if e[4]=='spike' and home(e) and e[0]<=10),homeS=sum(1 for e in pl if e[4]=='spike' and home(e)),
            M30=sum(1 for e in pl if e[4]=='mine' and e[0]<=30),j10=j10,jumps=jumps,fS=first('spike',fwd),fSe=first('sentinel',fwd),fG=first('gunner',fwd),Se1=first('sentinel'),
            hits=dict(hits),heal=sum(1 for e in ev if e[1]=='heal' and e[3]==side),H100=r100['kinds'].get('harvester',0),bb100=r100['kinds'].get('builder_bot',0),v100=r100['voltium_collected'],col=rr[-1][side]['titanium_collected'],vol=rr[-1][side]['voltium_collected'],hp=rr[-1][side]['core_hp'],
            bbuilt=g['result']['built'][side].get('builder_bot',0)))
json.dump(rows,open(f"{S}/table.json","w"))
sel=sys.argv[2:] 
for r in sorted(rows,key=lambda r:(r['me'],r['map'] or '',r['k'])):
    if sel and not any(s in r['me'] for s in sel): continue
    print(f"{r['me'][:9]:9s} v{r['ver']} {r['k']} {r['map']:8s} {r['side']} vs {r['op'][:9]:9s} {'W' if r['won'] else 'L'} {r['cond']} T{r['T']:4d} L1={r['L1']} hS10={r['homeS10']} hS={r['homeS']} M30={r['M30']} j10={r['j10']} j={r['jumps']} fS={r['fS']} fSe={r['fSe']} fG={r['fG']} hits={r['hits']} heal={r['heal']} H100={r['H100']} bb100={r['bb100']} bbT={r['bbuilt']} v100={r['v100']} vol={r['vol']} col={r['col']} hp={r['hp']}")
