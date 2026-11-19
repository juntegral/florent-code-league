import json,subprocess,sys,os,time
S=sys.argv[1]; SCORE={"sognefjord","aland","andoya","gotland","varanger"}
for mid in sys.argv[2:]:
    f=f"{S}/info/{mid}.json"
    if not os.path.exists(f):
        out=subprocess.run(["fcode","match","info",mid,"--json"],capture_output=True,text=True,timeout=120).stdout
        open(f,"w").write(out); time.sleep(1)
    inf=json.load(open(f))
    for g in inf["games"]:
        n=g["gameNumber"]; mp=g["mapName"]
        if mp in SCORE: print(mid[:8],n,mp,"SKIP score map"); continue
        rp=f"{S}/rep/{mid}_game_{n}.replay26"; dj=f"{S}/dec/{mid}_game_{n}.json"
        if not os.path.exists(dj):
            r=subprocess.run(["fcode","match","replay",mid,"--game",str(n),"--output",rp],capture_output=True,text=True,timeout=180)
            time.sleep(1)
            if not os.path.exists(rp): print("dl fail",mid,n,r.stdout[-200:],r.stderr[-200:]); continue
            subprocess.run([sys.executable,"-I","tools/replay/decode.py",rp,"--out",dj,"--entities"],capture_output=True)
        print(mid[:8],n,mp,g["turnsPlayed"],g["winCondition"],g["winnerSide"],g.get("turretsA"),g.get("turretsB"))
