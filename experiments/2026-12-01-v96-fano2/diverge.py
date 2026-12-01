"""First round where two decoded replays differ (per-round A/B state dicts).  python3 -I diverge.py X.json Y.json"""
import json, sys
a = json.load(open(sys.argv[1]))["rounds"]
b = json.load(open(sys.argv[2]))["rounds"]
for ra, rb in zip(a, b):
    if ra != rb:
        print("first diff r%d" % ra["r"])
        for t in "AB":
            for k in ra[t]:
                if ra[t][k] != rb[t].get(k):
                    print(" ", t, k, ra[t][k], rb[t].get(k))
        break
else:
    print("same for", min(len(a), len(b)), "rounds; lengths", len(a), len(b))
