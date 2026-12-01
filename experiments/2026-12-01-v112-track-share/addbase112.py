"""Queue the base (v75) game of every arm game in which a switch acted (as v104 addbase.py).
  python3 -I addbase112.py RES.jsonl JOBS.txt [MAP:SEAT ...]     (cells given are skipped: already decided)
An arm game where track.share never picked (no `DL track.share pick`: the core never wrote a shared tile, so the store and
every builder are as in the base) and land.intercept never built or walked is the base game (v104 checked this four times;
v112 re-checks it with the `--check` jobs). Base jobs go to the top of the jobs file (run112.py takes pending jobs in
file order)."""
import json
import sys

# cells where land.intercept is live in the base (mapcfg.py v91 / v97): there the arm's intercept is the base's, so the
# arm differs only where a builder used the board (DL track.share use); a game with picks and no use was checked to be the
# base game (aland A mirror s2: 1,080 / 2,840 both; andoya A mirror s1-s3)
LIVE = {("andoya", "A"), ("aland", "A")}
ONLY_L = "--only-l" in sys.argv
args = [a for a in sys.argv if a != "--only-l"]
res, jobs = args[1], args[2]
skip = set(tuple(c.split(":")) for c in args[3:])     # MAP:SEAT cells already decided (no more base games)
done = set()
need = []
for line in open(res):
    o = json.loads(line)
    k = (o["us"], o["opp"], o["map"], o["seat"], int(o["seed"]))
    done.add(k)
    live = (o["map"], o["seat"]) in LIVE and not o["us"].startswith("A4")
    acted = o.get("tr_use", 0) if live else (o.get("tr_pick", 0) or o.get("ic_spike", 0) or o.get("ic_go", 0) or o.get("zg", 0))
    if ONLY_L and o.get("us_w"):
        continue                    # --only-l: an arm win cannot be a new loss; its base game is not needed for the verdict
    if (o["map"], o["seat"]) not in skip and o["us"] not in ("v75", "A1", "A2", "A4") and acted:
        need.append(("v75",) + k[1:])
lines = open(jobs).read().splitlines()
have = set(tuple(l.split()[:4]) + (int(l.split()[4]),) for l in lines if len(l.split()) == 5 and not l.startswith("#"))
# "#= v75 OPP MAP SEAT SEED": a base game not run because the base is seed-invariant there (same game on seeds 1-3)
have |= set(tuple(l.split()[1:5]) + (int(l.split()[5]),) for l in lines if l.startswith("#= ") and len(l.split()) == 6)
add = [b for b in need if b not in done and b not in have]
open(jobs, "w").write("".join("%s %s %s %s %d\n" % b for b in add) + "\n".join(lines) + "\n")
print("queued", len(add), add)
