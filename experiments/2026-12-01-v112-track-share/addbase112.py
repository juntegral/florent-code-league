"""Queue the base (v75) game of every arm game in which a switch acted (as v104 addbase.py).
  python3 -I addbase112.py RES.jsonl JOBS.txt [MAP:SEAT ...]     (cells given are skipped: already decided)
An arm game where track.share never picked (no `DL track.share pick`: the core never wrote a shared tile, so the store and
every builder are as in the base) and land.intercept never built or walked is the base game (v104 checked this four times;
v112 re-checks it with the `--check` jobs). Base jobs go to the top of the jobs file (run112.py takes pending jobs in
file order)."""
import json
import sys

res, jobs = sys.argv[1], sys.argv[2]
skip = set(tuple(c.split(":")) for c in sys.argv[3:])     # MAP:SEAT cells already decided (no more base games)
done = set()
need = []
for line in open(res):
    o = json.loads(line)
    k = (o["us"], o["opp"], o["map"], o["seat"], int(o["seed"]))
    done.add(k)
    if (o["map"], o["seat"]) not in skip and o["us"] not in ("v75", "A1", "A2", "A4") and (o.get("tr_pick", 0) or o.get("ic_spike", 0) or o.get("ic_go", 0) or o.get("zg", 0)):
        need.append(("v75",) + k[1:])
lines = open(jobs).read().splitlines()
have = set(tuple(l.split()[:4]) + (int(l.split()[4]),) for l in lines if len(l.split()) == 5 and not l.startswith("#"))
add = [b for b in need if b not in done and b not in have]
open(jobs, "w").write("".join("%s %s %s %s %d\n" % b for b in add) + "\n".join(lines) + "\n")
print("queued", len(add), add)
