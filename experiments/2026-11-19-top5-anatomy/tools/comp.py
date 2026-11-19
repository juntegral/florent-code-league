"""compact per-side summary. usage: comp.py DEC.json [A|B|AB]"""
import json,sys,collections
def load(p): return json.load(open(p))
def summ(g,side):
    opp='B' if side=='A' else 'A'
    h=g['header']; cores={c['team']:c for c in h['cores']}
    def cc(t): x,y=cores[t]['pos']; return (x+0.5,y+0.5)
    def d(p,t):
        c=cc(t); return ((p[0]-c[0])**2+(p[1]-c[1])**2)**.5
    def ct(t):
        x,y=cores[t]['pos']; return {(x,y),(x+1,y),(x,y+1),(x+1,y+1)}
    ev=g['events']; life={l['id']:l for l in g['lifetimes']}
    out=[]
    op=[e for e in ev if e[1]=='place' and e[3]==side and e[4] not in('conveyor',)]
    out.append(' open: '+' '.join('%d:%s%s'%(e[0],{'builder_bot':'B','launcher':'L','spike':'S','sentinel':'Se','gunner':'G','mine':'M','harvester':'H','barrier':'Ba','splitter':'Sp'}[e[4]],('' if e[4]=='builder_bot' else '(%.0f/%.0f)'%(d((e[5],e[6]),side),d((e[5],e[6]),opp)))) for e in op[:26]))
    # throws = builder jumps
    jumps=[]
    for l in life.values():
        if l['kind']!='builder_bot' or l['team']!=side: continue
        px,py=l['x'],l['y']
        for r,x,y in l.get('path',[]):
            if abs(x-px)+abs(y-py)>1: jumps.append((r,(px,py),(x,y),l['id']))
            px,py=x,y
    jumps.sort()
    out.append(' throws n=%d: '%len(jumps)+' '.join('%d:(%.0f->%.0f)'%(r,d(a,opp),d(b,opp)) for r,a,b,i in jumps[:10]))
    # enemy bots thrown by us? jumps of opp builders near our launchers - skip
    fw=[e for e in ev if e[1]=='place' and e[3]==side and e[4] in('spike','sentinel','gunner','launcher','barrier','mine') and d((e[5],e[6]),opp)<=8]
    c=collections.Counter(e[4] for e in fw)
    out.append(' fwd(dEn<=8) %s first: '%dict(c)+' '.join('%d:%s(%.1f)'%(e[0],e[4][:2],d((e[5],e[6]),opp)) for e in fw[:10]))
    for victim,att,lab in ((opp,side,'we hit their core'),(side,opp,'they hit our core')):
        t=ct(victim); n=collections.Counter(); rs=[]
        for e in ev:
            if e[1]=='fire' and e[2]==att and (e[6],e[7]) in t: n[e[3]]+=1; rs.append(e[0])
            if e[1]=='attack' and e[3]==att and (e[6],e[7]) in t: n['builder']+=1; rs.append(e[0])
        out.append(' %s: %s r%s..%s'%(lab,dict(n),rs[0] if rs else None,rs[-1] if rs else None))
    # kills: what killed opp things; count removals of opp by kind, and own
    lost=collections.Counter(e[4] for e in ev if e[1]=='remove' and e[3]==side and e[4] not in ('conveyor','mine'))
    out.append(' lost(removed incl self-destroy): %s'%dict(lost))
    heals=sum(1 for e in ev if e[1]=='heal' and e[3]==side); atk=collections.Counter()
    for e in ev:
        if e[1]=='attack' and e[3]==side:
            atk['core' if (e[6],e[7]) in ct(opp) else 'other']+=1
    mines=sum(1 for e in ev if e[1]=='mine' and life.get(e[3],{}).get('team')==opp)
    out.append(' heals=%d builder_attacks=%s mines_hit_enemy=%d'%(heals,dict(atk),mines))
    rr=g['rounds']; s=[]
    for r in (30,60,100,200,400):
        if r<len(rr):
            a=rr[r][side]; k=a['kinds']; s.append('r%d ti%d col%d v%d bb%d H%d S%d Se%d G%d L%d M%d hp%d'%(r,a['titanium'],a['titanium_collected'],a['voltium_collected'],k.get('builder_bot',0),k.get('harvester',0),k.get('spike',0),k.get('sentinel',0),k.get('gunner',0),k.get('launcher',0),k.get('mine',0),a['core_hp']))
    out.append(' '+' | '.join(s))
    return out
if __name__=='__main__':
    g=load(sys.argv[1]); h=g['header']
    print(sys.argv[1].split('/')[-1][:8]+sys.argv[1][-12:-5],'%dx%d'%(h['width'],h['height']),'mode',h['game_mode'],'pit',h['pit'],'W=',g['result']['winner'],g['result']['win_condition'],g['result']['turns'], sys.argv[3] if len(sys.argv)>3 else '')
    for sd in (sys.argv[2] if len(sys.argv)>2 else 'AB'):
        print('['+sd+']'); print('\n'.join(summ(g,sd)))
