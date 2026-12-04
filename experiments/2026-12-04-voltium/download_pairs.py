import json, subprocess, os, sys
from concurrent.futures import ThreadPoolExecutor
sel=json.load(open('/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/vsel.json'))
F='.venv/bin/fcode'; out=sys.argv[1]; os.makedirs(out,exist_ok=True)
best={}
for mid,(a,b,ts) in sel.items():
    k=tuple(sorted((a,b)))
    best.setdefault(k,[]).append((ts,mid,a,b))
jobs=[]
for k,l in best.items():
    l.sort(reverse=True)
    for ts,mid,a,b in l[:1]:
        jobs.append((mid,a,b))
def do(j):
    mid,a,b=j
    info=json.loads(subprocess.run([F,'match','info',mid,'--json'],capture_output=True,text=True).stdout)
    m=info.get('match',info)
    for i,g in enumerate(info.get('games',m.get('games',[])),1):
        n=g.get('gameNumber',i)
        f='%s/%s~%s~%s~%s.r26'%(out,a.replace(' ','_'),b.replace(' ','_'),g['mapName'],mid[:6])
        if os.path.exists(f) and os.path.getsize(f)>0: continue
        subprocess.run(['timeout','120',F,'match','replay',mid,'--game',str(n),'--output',f],capture_output=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(do,jobs))
print('DONE')
