import json, sys
def load(n):
    return json.load(open("/tmp/claude-0/s/c1b/%s.json" % n))
def mirror(s, W=30):
    out = {}
    flip = {"east": "west", "west": "east"}
    for k, acts in s["sched"].items():
        o = []
        for a in acts:
            a = list(a)
            if a[1] == "m": a[2] = W - 1 - a[2]
            elif a[1] == "b": a[3] = W - 1 - a[3]; a[5] = flip.get(a[5], a[5])
            elif a[1] == "d": a[2] = W - 1 - a[2]
            o.append(tuple(a))
        out[k] = o
    return out
base = load(sys.argv[1]); bs = base["sched"] if base["team"] == "A" else mirror(base)
for n in sys.argv[2:]:
    s = load(n); ss = s["sched"] if s["team"] == "A" else mirror(s)
    same = all([tuple(x) for x in bs[k]] == [tuple(x) for x in ss.get(k, [])] for k in bs)
    print(n, "final", s["final"][s["team"]], "identical schedule to", sys.argv[1], same, "spawns", s["spawns"], "deaths", s["deaths"])
    if not same:
        for k in bs:
            a = [tuple(x) for x in bs[k]]; b = [tuple(x) for x in ss.get(k, [])]
            if a != b:
                da = [x for x in a if x not in b][:6]; db = [x for x in b if x not in a][:6]
                print("   builder", k, "only in base:", len([x for x in a if x not in b]), da, "\n   only in", n, len([x for x in b if x not in a]), db)
