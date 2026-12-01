import json,sys
d=json.load(open(sys.argv[1])); me=sys.argv[2]
cores={c['team']:c['pos'] for c in d['header']['cores']}
cx,cy=cores[me]
for e in d['lifetimes']:
    if e['kind'] in ('sentinel','gunner','spike','launcher'):
        d2=(e['x']-cx)**2+(e['y']-cy)**2
        if d2<=80:
            print(e['team'],e['kind'],(e['x'],e['y']),'d2',d2,'born',e['born'],'died',e['died'],'dir',e['dir'])
# core damage by firing sentinel position
from collections import Counter
fc=Counter()
for ev in d['events']:
    if ev[1]=='fire' and ev[2]!=me and ev[3] in('sentinel','gunner'):
        fc[(ev[3],ev[4],ev[5])]+=1
print(fc.most_common(10))
