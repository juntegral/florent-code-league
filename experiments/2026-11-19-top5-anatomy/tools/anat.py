"""anatomy of one decoded game for one side. usage: anat.py DEC.json SIDE [maxround]"""
import json,sys,collections
g=json.load(open(sys.argv[1])); side=sys.argv[2]; MAXR=int(sys.argv[3]) if len(sys.argv)>3 else 60
opp='B' if side=='A' else 'A'
h=g['header']; cores={c['team']:c for c in h['cores']}
def cc(t): x,y=cores[t]['pos']; return (x+0.5,y+0.5)
def d(p,t):
    c=cc(t); return ((p[0]-c[0])**2+(p[1]-c[1])**2)**.5
def core_tiles(t):
    x,y=cores[t]['pos']; return {(x,y),(x+1,y),(x,y+1),(x+1,y+1)}
print('map %dx%d mode=%s pit=%s coreA=%s coreB=%s result=%s %s turns=%d side=%s'%(h['width'],h['height'],h['game_mode'],h['pit'],cores['A']['pos'],cores['B']['pos'],g['result']['winner'],g['result']['win_condition'],g['result']['turns'],side))
ev=g['events']
byr=collections.defaultdict(list)
for e in ev: byr[e[0]].append(e)
life={l['id']:l for l in g.get('lifetimes',[])}
# timeline
bname={}
def bn(i):
    if i not in bname: bname[i]='b%d'%(len(bname)+1)
    return bname[i]
print('--- timeline (own places) r<=%d: round kind (x,y) dOwn dEnemy by'%MAXR)
for r in sorted(byr):
    if r>MAXR: break
    acts=[e for e in byr[r] if e[1]=='build_action' and e[3]==side]
    for e in byr[r]:
        if e[1]=='place' and e[3]==side:
            by=[a for a in acts if (a[6],a[7])==(e[5],e[6])]
            who=bn(by[0][2]) if by else ''
            if e[4]=='builder_bot': who=bn(e[2])
            print(' r%3d %-11s (%2d,%2d) dOwn=%4.1f dEn=%4.1f %s'%(r,e[4],e[5],e[6],d((e[5],e[6]),side),d((e[5],e[6]),opp),who))
        if e[1]=='fire' and e[2]==side and e[3]=='launcher':
            print(' r%3d THROW from (%d,%d) to (%d,%d) dEn=%4.1f'%(r,e[4],e[5],e[6],e[7],d((e[6],e[7]),opp)))
        if e[1]=='mine' :
            v=life.get(e[3]); 
            if v: print(' r%3d MINE at (%d,%d) victim team %s'%(r,e[4],e[5],v['team']))
        if e[1]=='remove' and e[3]==side and e[4] in('builder_bot','launcher','spike','sentinel','gunner','harvester'):
            print(' r%3d LOST %s (%d,%d)'%(r,e[4],e[5],e[6]))
# throws overall
thr=[e for e in ev if e[1]=='fire' and e[2]==side and e[3]=='launcher']
print('--- throws total %d; first %s; landing dEn dist: %s'%(len(thr),thr[0][0] if thr else None,sorted(collections.Counter(round(d((e[6],e[7]),opp)) for e in thr).items())))
# core damage attribution on opp core: per round match fire/attack events targeting core tiles
for victim,att in ((opp,side),(side,opp)):
    ct=core_tiles(victim); src=collections.Counter(); n=collections.Counter(); first=None;rs=[]
    for e in ev:
        if e[1]=='fire' and e[2]==att and (e[6],e[7]) in ct: n[e[3]]+=1; first=first if first is not None else e[0]; rs.append(e[0])
        if e[1]=='attack' and e[3]==att and (e[6],e[7]) in ct: n['builder']+=1; first=first if first is not None else e[0]; rs.append(e[0])
    tot=sum(-e[7] for e in ev if e[1]=='damage' and e[4]=='core' and e[3]==victim)
    heal=g['rounds'][-1][victim]['core_hp']
    print('--- hits on core of %s by %s: %s first_r=%s last_r=%s total_core_dmg=%d final_hp=%d'%(victim,att,dict(n),first,rs[-1] if rs else None,tot,heal))
# turret final positions relative
print('--- own turrets ever (kind: count, median dOwn, median dEn)')
import statistics
for k in ('launcher','spike','sentinel','gunner','mine','barrier','harvester'):
    L=[l for l in life.values() if l['team']==side and l['kind']==k]
    if L: print('  %-9s n=%3d dOwn med=%4.1f dEn med=%4.1f born med=%d  nearEnemy(<=6)=%d'%(k,len(L),statistics.median(d((l['x'],l['y']),side) for l in L),statistics.median(d((l['x'],l['y']),opp) for l in L),statistics.median(l['born'] for l in L),sum(1 for l in L if d((l['x'],l['y']),opp)<=6)))
# losses of own builders by cause approx
dm=collections.Counter()
for e in ev:
    if e[1]=='damage' and e[3]==side: dm[(e[4],e[7])]+=1
print('--- damage events taken by kind/delta:',sorted(dm.items(),key=lambda x:-x[1])[:12])
rr=g['rounds']
for r in (20,40,60,100,150,200,300):
    if r<len(rr):
        a=rr[r][side]; print('  r%d ti=%d col=%d volt=%d ammo=%d kinds=%s corehp=%d'%(r,a['titanium'],a['titanium_collected'],a['voltium_collected'],a['ammo'],a['kinds'],a['core_hp']))
