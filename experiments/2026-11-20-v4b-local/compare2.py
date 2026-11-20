import json
def load(n): return json.load(open("/tmp/claude-0/s/c1b/%s.json" % n))
def tf(s, fx, fy, W=30, H=20):
    flip = {"east": "west", "west": "east", "north": "south", "south": "north"}
    out = {}
    for k, acts in s["sched"].items():
        o = []
        for a in acts:
            a = list(a)
            if a[1] in ("m", "d"):
                if fx: a[2] = W - 1 - a[2]
                if fy: a[3] = H - 1 - a[3]
            elif a[1] == "b":
                if fx: a[3] = W - 1 - a[3]
                if fy: a[4] = H - 1 - a[4]
                d = a[5]
                if d and fx and d in ("east", "west"): d = flip[d]
                if d and fy and d in ("north", "south"): d = flip[d]
                a[5] = d
            o.append(tuple(a))
        out[k] = o
    return out
cf = tf(load("cf1"), True, True)
w = load("wer1")["sched"]
for k in cf:
    a = cf[k]; b = [tuple(x) for x in w[k]]
    oa = [x for x in a if x not in b]; ob = [x for x in b if x not in a]
    print("builder", k, "cf-only", len(oa), oa[:8], "\n          wer-only", len(ob), ob[:8], "\n          wer-only tail", [x for x in ob if x[0] > 900][-12:], "\n          cf-only tail", [x for x in oa if x[0] > 900][-12:])
