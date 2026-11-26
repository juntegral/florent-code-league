import json,os,sys
from collections import Counter
from multiprocessing import Pool
ROOT='/home/user/florent-code-league'
sys.path.insert(0,ROOT+'/tools/replay')
import graphfeat as G
FORBID={"sognefjord","aland","andoya","gotland","varanger","lofoten","samso","inari"}
rows=[json.loads(l) for l in open(ROOT+'/experiments/2026-11-26-lever-count/lever3_rows.jsonl')]
sel=json.load(open(ROOT+'/experiments/2026-11-26-lever-count/lever3_selected.json'))
path={(s['match_id'],s['game']):s for s in sel}
todo={}
for r in rows:
    x=r['R'].get('150')
    if x and x['reasons']['isolated']>0 and (r['group']=='b' or r['is_us']):
        todo.setdefault((r['match_id'],r['game']),[]).append((r['side'],r['group'],r['is_us']))
def work(k):
    s=path[k]; d=json.load(open(s['feat']))
    assert d['map'] not in FORBID
    for sd in 'AB': G.refuse_holdout(s['path'], d['map'], d['teams'][sd]['team_id'])
    sides=todo[k]; birth={}; ever=set(); iso={}; out=[]
    later={}
    for st in G.iter_states(s['path']):
        r=st.r
        for p,b in st.bld.items():
            if b['kind']=='harvester' and b['id'] not in birth: birth[b['id']]=r
        for sd,_,_ in sides:
            _,conn=G.flow_features(st,sd)
            ids={st.bld[p]['id'] for p in conn}
            if r<=150 and (r%5==0): ever|=ids
            if r==150:
                g=G.flow_graph(st,sd); cset=set(conn)
                for p,kd in g['nodes'].items():
                    if kd!='harvester' or p in cset or st.env(*p)!=G.ORE_TI: continue
                    hid=st.bld[p]['id']
                    if hid in ever: continue
                    if g['edges'].get(p) or p in g['leaks']: continue
                    # neighbours
                    nb=[st.bld.get((p[0]+dx,p[1]+dy)) for dx,dy in G.N4]
                    nk=Counter((b['kind'], b['team']==sd) for b in nb if b)
                    iso[hid]=(sd,p,150-birth[hid],dict((('%s_%s'%(a,'own' if o else 'enemy')),c) for (a,o),c in nk.items()))
            if 150<r<=180:
                for hid in iso:
                    if hid in ids and hid not in later: later[hid]=r
        if r>=180: break
    for hid,(sd,p,age,nk) in iso.items():
        pass
        out.append({'p':p,'k':k,'side':sd,'grp':[g for s2,g,_ in sides if s2==sd][0],'age':age,'nb':nk,'conn_by180':later.get(hid)})
    return out
if __name__=='__main__':
    res=[]
    with Pool(4) as pl:
        for o in pl.imap_unordered(work,list(todo)): res+=o
    json.dump(res,open('/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/iso_age.json','w'))
    for grp in 'ab':
        R=[x for x in res if x['grp']==grp]
        ages=sorted(x['age'] for x in R)
        print(grp,'isolated',len(R),'age<=5',sum(a<=5 for a in ages),'age<=10',sum(a<=10 for a in ages),'median',ages[len(ages)//2] if ages else None,'conn_by180',sum(1 for x in R if x['conn_by180']))
        print('  neighbour kinds',Counter(k for x in R for k in x['nb']).most_common(8),'no neighbour bld',sum(1 for x in R if not x['nb']))
