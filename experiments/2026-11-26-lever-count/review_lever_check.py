import json,os,sys
from collections import Counter,defaultdict
ROOT='/home/user/florent-code-league'
rows=[json.loads(l) for l in open(ROOT+'/experiments/2026-11-26-lever-count/lever3_rows.jsonl')]
feat={}
for r in rows:
    k=(r['match_id'],r['game'])
    if k not in feat:
        feat[k]=json.load(open(ROOT+'/ops/features/%s_%d.json'%k))
def ver(r):
    d=feat[(r['match_id'],r['game'])]; return d['teams'][r['side']]['version']
def share(rs,R='150'):
    c=Counter(); h=0; n=0; iso_sides=0
    for r in rs:
        x=r['R'].get(R)
        if not x: continue
        n+=1; h+=x['harvesters']
        for k,v in x['reasons'].items(): c[k]+=v
        c['delivering_ti']+=x['connected_ti']
        if x['reasons']['isolated']>0: iso_sides+=1
    return n,h,{k:'%.0f%%'%(100*v/h) for k,v in sorted(c.items())} if h else {}, iso_sides
A=[r for r in rows if r['group']=='a']; B=[r for r in rows if r['group']=='b']
us=[r for r in A if r['is_us']]; opp=[r for r in A if not r['is_us']]
print('group a sides us',len(us),'opp',len(opp),'group b sides',len(B))
print('kinds a', Counter(feat[(r['match_id'],r['game'])]['kind'] for r in us))
print('win_condition a', Counter(feat[(r['match_id'],r['game'])]['win_condition'] for r in us))
print('win_condition b', Counter(feat[(r['match_id'],r['game'])]['win_condition'] for r in B[::2]))
vc=Counter(ver(r) for r in us); print('our versions', sorted(vc.items()))
print('dates a', min(feat[(r['match_id'],r['game'])]['completed_at'] for r in us), max(feat[(r['match_id'],r['game'])]['completed_at'] for r in us))
print('us all      ', share(us))
print('opp in a    ', share(opp))
print('b all       ', share(B))
print('b losers    ', share([r for r in B if not r['won']]))
print('b winners   ', share([r for r in B if r['won']]))
print('us losers   ', share([r for r in us if not r['won']]))
print('us winners  ', share([r for r in us if r['won']]))
# by version band
for lo,hi in ((0,14),(15,19),(20,99)):
    s=[r for r in us if lo<=ver(r)<=hi]
    print('us ver %d-%d'%(lo,hi), share(s))
# opponents present
print('opp names a', Counter(r['opp_name'] for r in us).most_common())
# maps
print('maps a', Counter(r['map'] for r in us).most_common()); print('maps b', Counter(r['map'] for r in B[::2]).most_common())
# at r100 too
print('R100 us',share(us,'100')); print('R100 opp',share(opp,'100')); print('R100 b losers',share([r for r in B if not r['won']],'100'))
# condition on similar connected_ti ratio at r100? compute cut/iso for sides with ratio 0.8-1.25 at r100
def ratio(r,R,key='connected_ti'):
    o=[x for x in rows if x['match_id']==r['match_id'] and x['game']==r['game'] and x['side']!=r['side']]
    return o[0]
idx={(r['match_id'],r['game'],r['side']):r for r in rows}
def oth(r): return idx[(r['match_id'],r['game'],'B' if r['side']=='A' else 'A')]
def bin_(a,b):
    if b==0: return 'inf' if a>0 else 'eq0'
    q=a/b; return '<0.8' if q<0.8 else '>1.25' if q>1.25 else 'mid'
# isolated share among sides by r100 harvester-count parity
for grp,S in (('us',us),('b',B)):
    sel=[r for r in S if r['R'].get('100') and r['R'].get('150') and bin_(r['R']['100']['harvesters'],oth(r)['R']['100']['harvesters'])=='mid']
    print(grp,'harvesters r100 parity -> r150 shares',share(sel))
print('--- by map r150 (us losers vs b losers)')
for m in sorted(set(r['map'] for r in rows)):
    a=share([r for r in us if r['map']==m and not r['won']]); b=share([r for r in B if r['map']==m and not r['won']])
    print(m, 'us', a[0], a[2].get('cut'), a[2].get('isolated'), '| b', b[0], b[2].get('cut'), b[2].get('isolated'))
# connected_ti vs harvesters vs collected bins top-vs-top r150, and us-vs-top
print('--- excluding dovre r150')
print('us', share([r for r in us if r['map']!='dovre']))
print('b ', share([r for r in B if r['map']!='dovre']))
print('dovre us', share([r for r in us if r['map']=='dovre']))
print('dovre b ', share([r for r in B if r['map']=='dovre']))
print('dovre us v20+', share([r for r in us if r['map']=='dovre' and ver(r)>=20]))
print('--- seat effect connected_ti r150')
import statistics as S
for grp,Sx in (('us',us),('b',B),('opp',opp)):
    for seat in 'AB':
        v=[r['R']['150']['connected_ti'] for r in Sx if r['side']==seat and r['R'].get('150')]
        print(grp,seat,len(v),round(S.mean(v),2))
print('per side harvesters r150: us %.2f opp %.2f b %.2f'%(3851/905,5501/905,3349/888))
print('connected_ti per side r150: us %.2f opp %.2f b %.2f'%(S.mean([r['R']['150']['connected_ti'] for r in us if r['R'].get('150')]),S.mean([r['R']['150']['connected_ti'] for r in opp if r['R'].get('150')]),S.mean([r['R']['150']['connected_ti'] for r in B if r['R'].get('150')])))
# harvester ratio vs actual opponent r150
c={'<0.8':0,'mid':0,'>1.25':0,'eq0':0,'inf':0}
for r in us:
    if r['R'].get('150') and oth(r)['R'].get('150'):
        c[bin_(r['R']['150']['harvesters'],oth(r)['R']['150']['harvesters'])]+=1
print('our harvester ratio vs actual opponent r150', c)
