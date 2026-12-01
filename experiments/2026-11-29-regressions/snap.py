"""Our/opponent unit counts at r60/r100/r150 from the decoded games. Usage: python3 -I snap.py SCRATCH_DIR (after analyze.py)."""
import json, os, sys
S = sys.argv[1]
for x in json.load(open(os.path.join(S, "table.json"))):
    fn = [f for f in os.listdir(S) if f.endswith(".json") and f[:8] == x["gid"] and f != "table.json"][0]
    d = json.load(open(os.path.join(S, fn))); us = x["seat"]; op = "B" if us == "A" else "A"
    print(x["opp"][:6], "v%d" % x["ver"], x["gid"], us, "W" if x["W"] else "L")
    for r in (60, 100, 150):
        if r >= len(d["rounds"]): continue
        R = d["rounds"][r]; a = R[us]["kinds"]; b = R[op]["kinds"]
        print("    r%d us ti%d h%d b%d s%d g%d sp%d | op h%d b%d s%d g%d sp%d" % (r, R[us]["titanium"], a.get("harvester", 0), a.get("builder_bot", 0), a.get("sentinel", 0), a.get("gunner", 0), a.get("spike", 0), b.get("harvester", 0), b.get("builder_bot", 0), b.get("sentinel", 0), b.get("gunner", 0), b.get("spike", 0)))
