"""v1's 35 practice games against the top five: how v1 lost. usage: v1loss.py DEC_DIR"""
import json,glob,os,collections,statistics,sys
S=sys.argv[1]; maps=['senja','oresund','fano','dovre','hallands','tjorn','heimaey']
seat={'5eb2752e':('B','WER'),'1bb0e79b':('B','Merch'),'16d8aac3':('B','Cookie'),'4a8da3e3':('A','ADuck'),'a4344bf9':('A','O(1)')}
src={-2:'bb',-7:'gun',-12:'spk',-18:'sen',-40:'mine'}
tot=collections.Counter(); alllost=0; war=0; heals_cd=[]; fh_all=[]; last_all=[]; gun_games=collections.Counter()
print("opp map T cond | v1: built lost(by) lastBuilderRound Hmax Hlost heals col | opp: firstFwdSpike firstCoreHit hits col")
for f in sorted(glob.glob(S+"/*.json")):
    k=os.path.basename(f)[:8]
    if k not in seat: continue
    n=int(f[-6]); me,opn=seat[k]; op='B' if me=='A' else 'A'
    g=json.load(open(f)); ev=g['events']; life={l['id']:l for l in g['lifetimes']}; rr=g['rounds']
    cores={c['team']:c['pos'] for c in g['header']['cores']}
    x,y=cores[me]; ct={(x,y),(x+1,y),(x,y+1),(x+1,y+1)}
    d=lambda p:((p[0]-x-.5)**2+(p[1]-y-.5)**2)**.5
    bb=[l for l in life.values() if l['team']==me and l['kind']=='builder_bot']
    kill=collections.Counter()
    for e in ev:
        if e[1]=='damage' and e[3]==me and e[4]=='builder_bot' and e[8]<=0: kill[src.get(e[7],'?')]+=1
    lost=sum(1 for b in bb if b['died'] is not None)
    last=max([r for r in range(len(rr)) if rr[r][me]['kinds'].get('builder_bot',0)>0] or [0])
    hmax=max(r[me]['kinds'].get('harvester',0) for r in rr)
    hl=sum(1 for e in ev if e[1]=='remove' and e[3]==me and e[4]=='harvester')
    heals=sum(1 for e in ev if e[1]=='heal' and e[3]==me)
    fs=next((e[0] for e in ev if e[1]=='place' and e[3]==op and e[4]=='spike' and d((e[5],e[6]))<=8),None)
    hits=collections.Counter(); fh=None
    for e in ev:
        if e[1]=='fire' and e[2]==op and (e[6],e[7]) in ct:
            hits[e[3][:3]]+=1; fh=fh if fh is not None else e[0]
    cond=g['result']['win_condition']
    if maps[n-1]!='oresund':
        war+=1; tot.update(kill); alllost+= (lost==len(bb))
        if lost==len(bb): last_all.append(last)
        if hits.get('gun'): gun_games[opn]+=1
    if cond=='core_destroyed': heals_cd.append(heals)
    if fh is not None: fh_all.append(fh)
    print(f"{opn:6s} {maps[n-1]:8s} {g['result']['turns']:4d} {cond[:5]} | {len(bb)} lost{lost}({dict(kill)}) last{last} H{hmax} Hlost{hl} heal{heals} col{rr[-1][me]['titanium_collected']} | fS{fs} hit{fh} {dict(hits)} col{rr[-1][op]['titanium_collected']}")
print("combat-map games",war,"games where every v1 builder died",alllost,"builder deaths by cause",dict(tot),"sum",sum(tot.values()))
print("last-builder round in those games: min",min(last_all),"max",max(last_all))
print("heals in core_destroyed games: n",len(heals_cd),"min",min(heals_cd),"median",statistics.median(heals_cd),"max",max(heals_cd))
print("first core hit round: min",min(fh_all),"max",max(fh_all),"sorted",sorted(fh_all))
print("games with gunner hits on core by opponent",dict(gun_games))
