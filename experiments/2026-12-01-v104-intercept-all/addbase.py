"""Put the base (v75) game for every arm game where land.intercept acted at the front of the job queue (once).
  python3 -I addbase.py RES.jsonl JOBS.txt"""
import json
import sys

res = [json.loads(x) for x in open(sys.argv[1])]
jobs = open(sys.argv[2]).read().splitlines()
have = set(jobs) | {"%s %s %s %s %d" % (d["us"], d["opp"], d["map"], d["seat"], d["seed"]) for d in res}
new = []
for d in res:
    if d["us"] != "v75" and d.get("ic_spike", 0) + d.get("ic_go", 0) > 0:
        j = "v75 %s %s %s %d" % (d["opp"], d["map"], d["seat"], d["seed"])
        if j not in have:
            new.append(j)
            have.add(j)
open(sys.argv[2], "w").write("\n".join(new + jobs) + "\n")
print("added", new)
