import json,sys
d=json.load(open(sys.argv[1])); me=sys.argv[2]
R=d['rounds']; ev=d['events']
from collections import Counter
h=Counter(); dmg=Counter()
for e in ev:
    if e[1]=='heal' and e[3]==me: h[e[0]//50]+=1
for i in range(0,len(R),50):
    a=R[i][me]; b=R[min(i+49,len(R)-1)][me]
    k=b['kinds']
    print(i, 'ti',a['titanium'],'coll',b['titanium_collected']-a['titanium_collected'],'heals',h[i//50],'hp',a['core_hp'],'->',b['core_hp'],'ammo',b['ammo'],'harv',k.get('harvester',0),'sent',k.get('sentinel',0),'spk',k.get('spike',0),'gun',k.get('gunner',0),'bb',k.get('builder_bot',0))
