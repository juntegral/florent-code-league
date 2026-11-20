"""Make schedule variants from cf1.json (seat B coordinates).
V1: pulses of builder 1 only up to LAST, then harvesters at the given rounds/tiles; the pulser walks from round
    WALK_FROM to STAND by a fixed path (tiles listed) instead of CF's last moves."""
import json, sys
s = json.load(open("/tmp/claude-0/s/c1b/cf1.json"))
name, last, walk_from = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
path = json.loads(sys.argv[4])           # list of [x, y] after walk_from, one per round
tail = json.loads(sys.argv[5])           # list of [round, op, ...] appended (e.g. [997,"b","harvester",18,9,null])
acts = [a for a in s["sched"]["1"] if not (a[1] == "m" and a[0] >= walk_from)]
acts = [a for a in acts if not (a[0] > last and a[1] in ("b", "d"))]
for i, (x, y) in enumerate(path):
    acts.append([walk_from + i, "m", x, y])
first_pulse = min(a[0] for a in acts if a[1] == "b" and a[2] == "harvester" and a[0] > 100)
# pulses must not start before arrival
arrive = walk_from + len(path) - 1
acts = [a for a in acts if not (a[1] in ("b", "d") and first_pulse <= a[0] <= arrive)]
acts += [list(t) for t in tail]
acts.sort(key=lambda a: (a[0], {"d": 0, "b": 1, "m": 2}[a[1]]))
s["sched"]["1"] = acts
json.dump(s, open("/tmp/claude-0/s/c1b/%s.json" % name, "w"))
print(name, "arrive", arrive, "pulses", sum(1 for a in acts if a[1] == "b" and a[2] == "harvester" and a[0] > 100))
