import json
import sys
rows = {}
for line in open(sys.argv[1]):
    d = json.loads(line)
    rows[(d["us"], d["opp"], d["map"], d["seat"], d["seed"])] = d
keys = sorted(set(k[1:] for k in rows))
print("| opp | map | seat | seed | base | eye | same | tb/tle |")
print("|---|---|---|---|---|---|---|---|")
for k in keys:
    b, e = rows.get(("base",) + k), rows.get(("eye",) + k)

    def f(d):
        if d is None:
            return "-"
        if d.get("fail"):
            return "FAIL"
        return "%s r%s %s Ti %s" % ("W" if d["us_w"] else "L", d["turns"], d["cond"].replace("titanium_collected", "ti").replace("core_destroyed", "core"), d["us_ti"])
    same = "-"
    if b and e and not b.get("fail") and not e.get("fail"):
        same = "=" if (b["us_w"], b["turns"], b["us_ti"], b["op_ti"]) == (e["us_w"], e["turns"], e["us_ti"], e["op_ti"]) else "diff"
    tb = "%s/%s" % (sum(d.get("tb", 0) for d in (b, e) if d), sum(d.get("tle", 0) for d in (b, e) if d))
    print("| %s | %s | %s | %s | %s | %s | %s | %s |" % (k[0], k[1], k[2], k[3], f(b), f(e), same, tb))
