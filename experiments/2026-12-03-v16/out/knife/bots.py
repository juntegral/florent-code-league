"""Builder positions and actions per round: python3 -I bots.py REPLAY SIDE R0 R1"""
import sys,collections; sys.path.insert(0,'/home/user/florent-code-league/tools/replay'); from render import Game
g=Game(sys.argv[1]); side=sys.argv[2]; r0,r1=int(sys.argv[3]),int(sys.argv[4])
act=collections.defaultdict(list)
for e in g.d['events']:
    if r0<=e[0]<=r1 and e[1] in ('attack','heal','build_action','place','mine','damage') :
        act[e[0]].append(e)
for r in range(r0,r1+1):
    b=sorted((i,(x,y),hp) for i,(hp,d,x,y) in g._snap[r].items() if g.life.get(i,{}).get('team')==side and g.life[i]['kind']=='builder_bot')
    ev=[e for e in act[r] if (len(e)>3 and e[3]==side) or e[1] in('attack','heal')]
    print(r,'Ti',g.d['rounds'][r][side]['titanium'],' '.join('%d@%s/%d'%(i,p,hp) for i,p,hp in b),'|',' '.join(str(e[1:]) for e in ev if e[1]!='damage')[:240])
