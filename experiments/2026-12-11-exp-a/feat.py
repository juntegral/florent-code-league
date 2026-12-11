import json,sys,os,glob
sys.path.insert(0,'/home/user/florent-code-league/tools/replay');import decode
res,rep=sys.argv[1],sys.argv[2]
out=[]
for l in open(res):
    r=json.loads(l)
    if r.get('fail'): continue
    p=(glob.glob(os.path.join(rep,"cli-"+r["key"][:16]+"-*.replay26")) or [os.path.join(rep,r["key"][:16]+".replay26")])[0]
    if not os.path.exists(p): continue
    us=r['seat']; them='B' if us=='A' else 'A'
    D=decode.decode(p,True)
    cx,cy=[c for c in D['header']['cores'] if c['team']==us][0]['pos']
    ex,ey=[c for c in D['header']['cores'] if c['team']==them][0]['pos']
    foot={(cx+dx,cy+dy) for dx in (0,1) for dy in (0,1)}
    efoot={(ex+dx,ey+dy) for dx in (0,1) for dy in (0,1)}
    def near(x,y,f): return min(max(abs(x-a),abs(y-b)) for a,b in f)
    ps=[ev for ev in D['events'] if ev[1]=='place' and ev[4]=='sentinel' and ev[3]==them and near(ev[5],ev[6],foot)<=6]
    os_=[ev for ev in D['events'] if ev[1]=='place' and ev[4]=='sentinel' and ev[3]==us and near(ev[5],ev[6],efoot)<=6]
    shots=[ev for ev in D['events'] if ev[1]=='fire' and ev[2]==them and ev[3]=='sentinel' and (ev[6],ev[7]) in foot]
    f0=ps[0][0] if ps else None
    row={'map':r['map'],'seat':us,'w':r['winner']==us,'cond':r['cond'],'turns':r['turns'],'esent_near':len(ps),'first_esent':f0,'core_shots':len(shots),'our_sent_near_enemy':len(os_)}
    if f0 is not None:
        R=D['rounds'][f0]
        row.update({'ti_us':R[us]['titanium'],'ti_them':R[them]['titanium'],'ammo_us':R[us]['ammo'],'ammo_them':R[them]['ammo'],'coll_us':R[us]['titanium_collected'],'coll_them':R[them]['titanium_collected'],'bots_us':R[us].get('builder_bots'),'bots_them':R[them].get('builder_bots')})
    out.append(row)
json.dump(out,open(sys.argv[3],'w'))
