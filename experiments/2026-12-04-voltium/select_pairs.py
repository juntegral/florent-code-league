import json, subprocess
T = ["TF","Fable Maximus","Merch Trader","Clankers","Cookie SE","Coreflood","jazz 2","Pantheon"]
F='.venv/bin/fcode'
seen={}
for t in T:
    r=subprocess.run([F,'match','list','--team',t,'--limit','100','--json'],capture_output=True,text=True)
    for m in json.loads(r.stdout)['matches']:
        a,b=m['teamAName'].strip(),m['teamBName'].strip()
        if a in T and b in T and a!=b: seen[m['id']]=(a,b,m.get('createdAt'))
print(len(seen))
from collections import Counter
c=Counter(tuple(sorted(v[:2])) for v in seen.values())
for k,v in c.most_common(): print(k,v)
json.dump(seen,open('/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/vsel.json','w'))
