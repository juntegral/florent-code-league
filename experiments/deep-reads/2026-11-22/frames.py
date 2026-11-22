#!/usr/bin/env python3
"""Render frames: arm-divergence rounds (ours, EMPEROR's), the decisive action and +15. Usage: python3 -I frames.py"""
import json, os, subprocess, sys
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..",".."))
SCR=os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
M={"B":"9b439a18-02e8-438c-9299-839da5ee45cb","A":"679ade93-9aee-4d56-848c-3614052cab04","C":"72c9999d-1ed1-4d28-a410-9cab1bd91384"}
MAPS=["heimaey","tjorn","senja","dovre","hallands"]
DEC={("B",1):136,("A",1):146,("C",1):135,("B",2):126,("A",2):97,("C",2):113,("B",3):9,("A",3):9,("C",3):9,("B",4):250,("A",4):353,("B",5):49,("A",5):32}
ad=json.load(open("armdiff.json"))
os.makedirs("frames",exist_ok=True)
for (arm,g),d in DEC.items():
    rs={d,d+15}
    k=f"{arm}_{g}"
    if k in ad:
        for v in (ad[k]["d_us"],ad[k]["d_emp_after_us"]):
            if v is not None: rs.add(v)
    p=f"{SCR}/replays/{M[arm]}_game_{g}.replay26"
    out=os.path.abspath(f"frames/{arm}_{g}_{MAPS[g-1]}.png")
    rs=sorted(rs)
    c=[sys.executable,"-I",os.path.join(ROOT,"tools/replay/render.py"),p,"--rounds",",".join(map(str,rs)),"--out",out]
    r=subprocess.run(c,capture_output=True,text=True,cwd=ROOT)
    print(k,rs,"->",out,"" if r.returncode==0 else "EXIT %d %s"%(r.returncode,r.stderr[-200:]),flush=True)
