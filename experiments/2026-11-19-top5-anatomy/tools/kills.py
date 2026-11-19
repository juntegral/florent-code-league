"""what damages each side's things: per victim kind, by delta (2=builder,7=gunner,12=spike,18=sentinel,40=mine). usage kills.py DEC"""
import json,sys,collections
g=json.load(open(sys.argv[1])); ev=g['events']
src={-2:'bb',-7:'gun',-12:'spk',-18:'sen',-40:'mine'}
for side in 'AB':
    c=collections.defaultdict(collections.Counter)
    for e in ev:
        if e[1]=='damage' and e[3]==side: c[e[4]][src.get(e[7],str(e[7]))]+=1
    rem=collections.Counter(e[4] for e in ev if e[1]=='remove' and e[3]==side)
    print(side,'damage events taken:',{k:dict(v) for k,v in c.items()},'| removed:',dict(rem))
# sentinel lifetimes
for l in g['lifetimes']:
    if l['kind']=='sentinel': print('  sentinel',l['team'],'at',(l['x'],l['y']),'born',l['born'],'died',l['died'],'hp_last',l['hp_last'])
