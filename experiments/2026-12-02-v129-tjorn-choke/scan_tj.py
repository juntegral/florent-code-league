"""Scan decoded tjorn replays: enemy entities on / near the cheat tiles and the enemy builder throws."""
import json, sys, os, subprocess
ROOT, R, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops/scoreboard_rows.jsonl"))]
want = [r for r in rows if r.get("map") == "tjorn" and (r.get("ver") or 0) >= int(sys.argv[4])]
opps = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None
os.makedirs(OUT, exist_ok=True)
CHEAT = {"A": [(7, 10), (8, 10), (8, 11), (6, 9), (6, 11)], "B": [(14, 10), (13, 10), (13, 11), (15, 9), (15, 11)]}
for r in sorted(want, key=lambda r: (r["opp"], r["seat"], r["ver"])):
    if opps and r["opp"] not in opps:
        continue
    gid = r["gid"]
    rp = os.path.join(R, gid + ".replay26")
    if not os.path.exists(rp):
        print(gid, "missing"); continue
    js = os.path.join(OUT, gid + ".json")
    if not os.path.exists(js):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/decode.py"), rp, "--out", js, "--entities"],
                       capture_output=True)
    d = json.load(open(js))
    us = r["seat"]; en = "B" if us == "A" else "A"
    cheat = CHEAT[us]
    lt = {l["id"]: l for l in d["lifetimes"]}
    notes = []
    for e in d["events"]:
        if e[1] == "place" and e[3] == en and (e[5], e[6]) in cheat and e[4] != "builder_bot":
            notes.append("%s%s@r%d" % (e[4][:4], (e[5], e[6]), e[0]))
    # enemy builders standing on cheat tiles: first round
    for l in d["lifetimes"]:
        if l["team"] != en or l["kind"] != "builder_bot":
            continue
        path = [[l["born"], l["x"], l["y"]]] + l.get("path", [])
        for rr, x, y in path:
            if (x, y) in cheat[:3]:
                notes.append("bot%s@r%d(born r%d)" % ((x, y), rr, l["born"]))
                break
    # sentinel at the cheat tile itself: alive span
    for l in d["lifetimes"]:
        if l["team"] == en and l["kind"] in ("sentinel", "gunner", "spike") and (l["x"], l["y"]) == cheat[0]:
            notes.append("%s@cheat %s-%s dir %s" % (l["kind"], l["born"], l["died"], l["dir"]))
    print(gid[:8], gid[-1], r["opp"][:8], "us", us, "v%s" % r["ver"], "W" if r["result"] else "L", r["rounds"], " ".join(notes[:10]))
