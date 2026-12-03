"""Placement/removal timeline r0..R for both sides: python3 -I tl.py REPLAY R"""
import sys; sys.path.insert(0,'/home/user/florent-code-league/tools/replay'); from render import Game
g=Game(sys.argv[1]); R=int(sys.argv[2])
for e in g.d['events']:
    if e[0]>R: break
    if e[1]=='place' and e[4]!='builder_bot': print(e[0],e[3],'+',e[4],(e[5],e[6]))
    elif e[1]=='place': print(e[0],e[3],'+bot',(e[5],e[6]))
    elif e[1]=='remove':
        k=g.removed_hp.get((e[0],e[2]),1)
        print(e[0],e[3],'-',e[4],(e[5],e[6]),'KILLED' if k<=0 else 'gone')
for r in range(0,R+1,10): print('r',r,{s:(g.d['rounds'][r][s]['titanium'],g.d['rounds'][r][s]['titanium_collected'],g.d['rounds'][r][s]['voltium_collected']) for s in 'AB'})
