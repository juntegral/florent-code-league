import json,sys,os,glob
sys.path.insert(0,'/home/user/florent-code-league/tools/replay');import decode
res,rep,feat=sys.argv[1],sys.argv[2],sys.argv[3]
fk={(x['map'],x['seat']):x for x in json.load(open(feat))}
tot=0; best=[]
D8=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
for l in open(res):
    r=json.loads(l)
    f=fk.get((r['map'],r['seat']))
    if not f or f['esent_near']==0 or f['w']: continue
    p=glob.glob(os.path.join(rep,'cli-'+r['key'][:16]+'-*.replay26'))[0]
    us=r['seat']; them='B' if us=='A' else 'A'
    D=decode.decode(p,True)
    cx,cy=[c for c in D['header']['cores'] if c['team']==us][0]['pos']
    foot={(cx+dx,cy+dy) for dx in (0,1) for dy in (0,1)}
    shooters=set()
    for ev in D['events']:
        if ev[1]=='fire' and ev[2]==them and ev[3]=='sentinel' and (ev[6],ev[7]) in foot: shooters.add((ev[4],ev[5]))
    S_=list(shooters)
    if not S_: continue
    W,H=D['header']['width'],D['header']['height']
    rows=D['header']['rows']
    # best site: any tile, any direction, count shooters on its ray within reach
    bestc=0
    for x in range(W):
        for y in range(H):
            if rows[y][x] in '15' or (x,y) in foot or (x,y) in shooters: continue
            for dx,dy in D8:
                reach=4 if dx and dy else 5
                c=sum(1 for n in range(1,reach+1) if (x+dx*n,y+dy*n) in shooters)
                bestc=max(bestc,c)
    best.append((len(S_),bestc))
import collections
print('games',len(best)); print('shooters vs best single-line coverage', collections.Counter(best).most_common(20))
print('mean shooters',sum(a for a,b in best)/len(best),'mean best cover',sum(b for a,b in best)/len(best))
