"""cf9 games whose first state difference at r_div is only the store (our core's communication values; no action differs): which store slots differ
(arg8-cf/storediff.py for the argument-9 folders).  python3 -I experiments/2026-11-25-arg9-material/storediff9.py  -> storediff9.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
import branch
HERE = common.HERE
out = {}
print("$ python3 -I experiments/2026-11-25-arg9-material/storediff9.py")
for f in sorted(os.listdir(os.path.join(HERE, "cf"))):
    d = json.load(open(os.path.join(HERE, "cf", f)))
    if d.get("r_div") is None or d["diffs"]:
        continue
    W = os.path.join(common.WORK9, d["gid"])
    a, _ = branch.state_rows(os.path.join(W, "local.replay26"))
    b, _ = branch.state_rows(os.path.join(W, "cf_base.replay26"))
    r = d["r_div"]
    ca, cb = a[r]["comm"][d["seat"]], b[r]["comm"][d["seat"]]
    other = "B" if d["seat"] == "A" else "A"
    out[d["gid"]] = {"arm": d["arm"], "team": d["team"], "map": d["map"], "r_fire": d["r_fire"], "r_div": r, "slots_differ": [i for i in range(len(ca or [])) if (ca or [None] * 99)[i] != (cb or [None] * 99)[i]],
                     "store_arm": list(ca or []), "store_cf": list(cb or []), "opp_store_same": a[r]["comm"][other] == b[r]["comm"][other]}
    print(d["gid"][:8] + d["gid"][-2:], d["arm"], d["team"], d["map"], "r_fire", d["r_fire"], "r_div", r, "slots", out[d["gid"]]["slots_differ"], flush=True)
json.dump(out, open(os.path.join(HERE, "storediff9.json"), "w"), indent=1)
