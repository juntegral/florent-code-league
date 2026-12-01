"""v87 server table: per decoded sognefjord game (S/games.txt + S/dec/), Ti collected and alive Ti harvesters us / them
at r100 / r200 / r500 / end, the Ti ores each side holds at r200, our opening check (core-side pair r10 / r13), our
spikes on their half (raid) and the enemy buildings they killed, their spikes on our half and our lines they killed.
  python3 -I srv87.py S"""
import collections
import json
import sys

S = sys.argv[1]
for ln in open(S + "/games.txt"):
    m, g, us, opp, ver, res, rounds = ln.split()
    d = json.load(open("%s/dec/%s_game_%s.json" % (S, m, g)))
    th = "B" if us == "A" else "A"
    W = d["header"]["width"]
    rows = d["header"]["rows"]
    ti = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "2"}
    R = d["rounds"]
    L = d["lifetimes"]
    nR = len(R) - 1

    def alive(t, r):
        return sorted((e["x"], e["y"]) for e in L if e["team"] == t and e["kind"] == "harvester" and (e["x"], e["y"]) in ti
                      and e["born"] <= r and (e["died"] is None or e["died"] > r))

    half = {t: ((lambda x: x < W // 2) if t == "A" else (lambda x: x >= W // 2)) for t in "AB"}
    fires = {}
    for e in d["events"]:
        if e[1] == "fire":
            fires.setdefault((e[0], e[6], e[7]), e[3])
    killer = {}
    for e in d["events"]:
        if e[1] == "damage":
            killer[e[2]] = fires.get((e[0], e[5], e[6]), "?")
    def killed_by_spike(victim, half_of):
        c = collections.Counter()
        for e in L:
            if e["team"] == victim and e["died"] is not None and half[half_of](e["x"]) and killer.get(e["id"]) == "spike" \
                    and e["kind"] != "spike":
                c[e["kind"]] += 1
        return dict(c)
    pts = [100, 200, 500, nR]
    ti_s = " ".join("%d/%d" % (R[min(r, nR)][us]["titanium_collected"], R[min(r, nR)][th]["titanium_collected"]) for r in pts)
    hv_s = " ".join("%d/%d" % (len(alive(us, r)), len(alive(th, r))) for r in pts)
    first = sorted((e["born"], e["x"], e["y"]) for e in L if e["team"] == us and e["kind"] == "harvester")[:2]
    our_raid = [e for e in L if e["team"] == us and e["kind"] == "spike" and half[th](e["x"])]
    their_raid = [e for e in L if e["team"] == th and e["kind"] == "spike" and half[us](e["x"])]
    life = lambda es: sorted((e["died"] if e["died"] is not None else nR) - e["born"] for e in es)
    med = lambda xs: xs[len(xs) // 2] if xs else None
    print("%s v%s %s seat %s %s r%s" % (opp, ver, m[:8] + "_g" + g, us, "L" if res.startswith("0") else "W", rounds))
    print("  Ti us/them r100 r200 r500 end: %s | Ti harv alive: %s" % (ti_s, hv_s))
    print("  ores r200 us %s | them %s" % (alive(us, 200), alive(th, 200)))
    print("  opening first harv %s | ours rebuilt after r200: %d" % (first, sum(1 for e in L if e["team"] == us and
                                                                               e["kind"] == "harvester" and e["born"] > 200)))
    print("  our spikes on their half %d (median life %s), killed of theirs by spike there %s" % (
        len(our_raid), med(life(our_raid)), killed_by_spike(th, th)))
    print("  their spikes on our half %d (median life %s), killed of ours by spike there %s" % (
        len(their_raid), med(life(their_raid)), killed_by_spike(us, us)))
