"""v89: where the enemy spikes stand on our half of dovre (server games of S/games.txt, decoded in S/dec), per seat:
tile -> games (by team) with an enemy spike born there by R1 (default 200), earliest round; the tiles our own conveyors /
harvesters used by r150 in how many games (a mine there blocks our own lines); and each enemy builder's first tile on our
half (walk or throw) with its round.
  python3 -I spk89.py S SEAT [R1]"""
import collections
import json
import sys

S, SEAT = sys.argv[1], sys.argv[2]
R1 = int(sys.argv[3]) if len(sys.argv) > 3 else 200
half = (lambda x, y: x + y < 29) if SEAT == "A" else (lambda x, y: x + y > 29)
spk = collections.defaultdict(lambda: collections.defaultdict(set))
first = {}
ours = collections.Counter()
entry = collections.Counter()
n = 0
for ln in open(S + "/games.txt"):
    m, g, us, opp, ver, res, rounds = ln.split()[:7]
    if us != SEAT:
        continue
    n += 1
    d = json.load(open("%s/dec/%s_game_%s.json" % (S, m, g)))
    th = "B" if us == "A" else "A"
    tag = "%s%s" % (opp[:3], "W" if res.startswith("1") else "L")
    seen = set()
    for e in d["lifetimes"]:
        if e["team"] == th and e["kind"] == "spike" and e["born"] <= R1 and half(e["x"], e["y"]):
            t = (e["x"], e["y"])
            spk[t][tag].add(m[:8])
            first[t] = min(first.get(t, 9999), e["born"])
        if e["team"] == us and e["kind"] in ("conveyor", "harvester") and e["born"] <= 150 and (e["x"], e["y"]) not in seen:
            seen.add((e["x"], e["y"]))
            ours[(e["x"], e["y"])] += 1
    # enemy builders: first round on our half (from the place / move events)
    pos = {}
    for ev in d["events"]:
        if ev[3] != th:
            continue
        if ev[1] in ("place",) and ev[4] == "builder_bot":
            pos[ev[2]] = (ev[0], ev[5], ev[6])
        elif ev[1] in ("move", "thrown", "land", "launch") and len(ev) >= 6:
            pass
    for e in d["lifetimes"]:
        if e["team"] == th and e["kind"] == "builder_bot":
            pass
print("seat %s, %d games; enemy spikes on our half born <= r%d: tile first-round games-by-team | our lines there (games of %d)" % (
    SEAT, n, R1, n))
for t, by in sorted(spk.items(), key=lambda kv: -sum(len(v) for v in kv[1].values())):
    print("  %-8s r%-4d %-3d %s | ours %d" % ("%d,%d" % t, first[t], sum(len(v) for v in by.values()),
                                              " ".join("%s:%d" % (k, len(v)) for k, v in sorted(by.items())), ours[t]))
