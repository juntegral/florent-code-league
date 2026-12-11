import json,sys,os,glob
from collections import Counter
sys.path.insert(0,'/home/user/florent-code-league/tools/replay');import decode
res,rep,feat=sys.argv[1],sys.argv[2],sys.argv[3]
fk={(x['map'],x['seat']):x for x in json.load(open(feat))}
agg={True:Counter(),False:Counter()}
n={True:0,False:0}
for l in open(res):
    r=json.loads(l)
    f=fk.get((r['map'],r['seat']))
    if not f or f['esent_near']==0: continue
    p=glob.glob(os.path.join(rep,'cli-'+r['key'][:16]+'-*.replay26'))[0]
    us=r['seat']; them='B' if us=='A' else 'A'
    D=decode.decode(p,True)
    cx,cy=[c for c in D['header']['cores'] if c['team']==us][0]['pos']
    foot={(cx+dx,cy+dy) for dx in (0,1) for dy in (0,1)}
    def near(x,y): return min(max(abs(x-a),abs(y-b)) for a,b in foot)
    sent={}  # pos -> alive
    dmg=Counter()
    w=f['w']; n[w]+=1
    for ev in D['events']:
        k=ev[1]
        if k=='place' and ev[4]=='sentinel' and ev[3]==them and near(ev[5],ev[6])<=6: sent[(ev[5],ev[6])]=True
        elif k=='fire' and ev[2]==us and (ev[6],ev[7]) in sent: dmg[ev[3]]+=1
        elif k=='attack' and ev[3]==us and (ev[6],ev[7]) in sent: dmg['builder']+=1
        elif k=='remove' and ev[4]=='sentinel' and ev[3]==them and (ev[5],ev[6]) in sent: dmg['killed']+=1; sent[(ev[5],ev[6])]=False
    dmg['sentinels']+=len(sent)
    agg[w]+=dmg
for w in (True,False):
    print('won' if w else 'lost', n[w], dict(agg[w]))
