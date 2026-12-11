import json,sys,os,glob
from collections import Counter
sys.path.insert(0,'/home/user/florent-code-league/tools/replay');import decode
res,rep,feat=sys.argv[1],sys.argv[2],sys.argv[3]
fk={(x['map'],x['seat']):x for x in json.load(open(feat))}
agg={True:Counter(),False:Counter()}; n={True:0,False:0}
for l in open(res):
    r=json.loads(l)
    f=fk.get((r['map'],r['seat']))
    if not f or f['esent_near']==0: continue
    p=glob.glob(os.path.join(rep,'cli-'+r['key'][:16]+'-*.replay26'))[0]
    us=r['seat']; them='B' if us=='A' else 'A'
    D=decode.decode(p,True)
    f0=f['first_esent']; end=min(len(D['rounds'])-1,f0+30)
    w=f['w']; n[w]+=1
    c=agg[w]
    c['income']+=D['rounds'][end][us]['titanium_collected']-D['rounds'][f0][us]['titanium_collected']
    c['ti_start']+=D['rounds'][f0][us]['titanium']
    for ev in D['events']:
        if f0<=ev[0]<=end:
            if ev[1]=='place' and ev[3]==us: c['b_'+ev[4]]+=1
            if ev[1]=='heal' and ev[3]==us: c['heal']+=1
            if ev[1]=='attack' and ev[3]==us: c['attack']+=1
for w in (True,False):
    print('won' if w else 'lost',n[w],{k:round(v/n[w],1) for k,v in sorted(agg[w].items())})
