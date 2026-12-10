"""Enemy spikes that fired at our economy (harvester/conveyor/splitter): spike tile, first/last fire round, hits,
our pieces of that kind removed on the hit tiles, and our attack/heal-free damage dealt back (damage events on the spike).
  python3 -I out/spikehits.py DECODED.json US"""
import json, sys, collections
d = json.load(open(sys.argv[1])); us = sys.argv[2]; th = "A" if us == "B" else "B"
ev = d["events"]
econ = {}
for e in ev:
    if e[1] == "damage" and e[3] == us and e[4] in ("conveyor", "harvester", "splitter"):
        econ.setdefault((e[0], e[5], e[6]), e[4])
sp = collections.OrderedDict()
for e in ev:
    if e[1] == "fire" and e[2] == th and e[3] == "spike":
        k = (e[4], e[5]); t = (e[0], e[6], e[7])
        if t in econ:
            s = sp.setdefault(k, {"first": e[0], "last": e[0], "hits": 0, "tiles": set()})
            s["last"] = e[0]; s["hits"] += 1; s["tiles"].add((e[6], e[7]))
rem = collections.Counter()
for e in ev:
    if e[1] == "remove" and e[3] == us and e[4] in ("conveyor", "harvester", "splitter"):
        for k, s in sp.items():
            if (e[5], e[6]) in s["tiles"] and s["first"] <= e[0] <= s["last"] + 1:
                rem[k] += 1
hurt = collections.Counter(); heal = collections.Counter()
for e in ev:
    if e[1] == "damage" and e[3] == th and e[4] == "spike": hurt[(e[5], e[6])] += -e[7]
    if e[1] == "heal" and e[3] == th and (e[6], e[7]) in sp: heal[(e[6], e[7])] += 1
c = d["header"]["cores"]; print("cores", c)
for k, s in sp.items():
    print("enemy spike %s fired r%d-%d at our econ %d times, %d tiles, our pieces removed %d; damage taken %d, enemy heals on it %d"
          % (k, s["first"], s["last"], s["hits"], len(s["tiles"]), rem[k], hurt[k], heal[k]))
