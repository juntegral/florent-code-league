"""Ring fires of the RING20 reruns of the 35 argument-9 ring server games (runs_ring/): per game the DL lines (chain.plan, ring,
barrier) = fires, the ring complete round (tiles of the plan built, from the replay: m9.b1_analyze, the argument-9 material's own
function), the first divergence from the old server game (all rows, and the first round with an entity or team-number
difference: the store ignored) and whether it precedes the first fire.
  python3 -I experiments/2026-11-25-build-b1e3fix/ringfires.py"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-25-arg9-material"))
import common9 as common
import m9, branch

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(common.SCRATCH, "b1e3fix", "ring")


def first_nostore(server, local):
    a, _ = branch.state_rows(server); b, _ = branch.state_rows(local)
    for i in range(min(len(a), len(b))):
        if a[i]["ents"] != b[i]["ents"] or any(a[i][t] != b[i][t] for t in "AB"):
            return i
    return None


gs, _ = common.load9()
G = {g["gid"]: g for g in gs if g["arm"] == "ring"}
old = {}
for gid in G:
    p = os.path.join(HERE, "..", "2026-11-25-arg9-material", "runs", gid + ".json")
    old[gid] = [d for d in json.load(open(p))["dl"] if d[5] == "chain.plan" and d[6] == "ring"]
rows = []
for gid, g in sorted(G.items(), key=lambda kv: (kv[1]["map"], kv[1]["team"])):
    run = json.load(open(os.path.join(HERE, "runs_ring", gid + ".json")))
    seat = g["seat"]
    ga = m9.track(os.path.join(WORK, gid, "local.replay26"), seat)
    errp = os.path.join(WORK, gid, "armlog.err")
    res = m9.b1_analyze(ga, seat, run, errp, None)
    fires = [[d[1], d[2], list(d[4])] for d in run["dl"] if d[5] == "chain.plan" and d[6] == "ring"]
    ofires = [[d[1], d[2], list(d[4])] for d in old[gid]]
    fd_all = run["local_first_divergence"]
    fd_ns = first_nostore(g["path"], os.path.join(WORK, gid, "local.replay26"))
    row = {"gid": gid, "team": g["team"], "map": g["map"], "seat": seat, "fires_new": fires, "fires_old_server": ofires,
           "div_all": fd_all, "div_nostore": fd_ns,
           "ring_complete": [f.get("ring_complete_round") for f in res.get("fires", [])],
           "planned": [f.get("planned") for f in res.get("fires", [])],
           "built_in_60": [f.get("built_in_60") for f in res.get("fires", [])],
           "stats_ring_plans_log": None}
    rows.append(row)
    f0 = min([f[0] for f in fires], default=None)
    print("%-8s %-12s %-8s %s fires_new=%s old=%s div_all=%s div_nostore=%s complete=%s planned=%s" % (
        g["team"][:8], g["map"], "", seat, [f[0] for f in fires], [f[0] for f in ofires], fd_all, fd_ns, row["ring_complete"], row["planned"]))
json.dump(rows, open(os.path.join(HERE, "ringfires.json"), "w"), indent=1)
tot_new = sum(len(r["fires_new"]) for r in rows); tot_old = sum(len(r["fires_old_server"]) for r in rows)
print("fires total: new %d, old server %d" % (tot_new, tot_old))
late = [(r["team"], r["map"], f[0]) for r in rows for f in r["fires_new"] if f[0] > 20]
print("fires after r20:", late)
dov = [r for r in rows if r["map"] == "dovre"]
print("dovre games %d: fire at r1 in %d; ring complete <= r7 in %d" % (len(dov), sum(1 for r in dov if r["fires_new"] and r["fires_new"][0][0] <= 1),
      sum(1 for r in dov if r["ring_complete"] and r["ring_complete"][0] is not None and r["ring_complete"][0] <= 7)))
print("games with more than one fire:", [(r["team"], r["map"], [f[0] for f in r["fires_new"]]) for r in rows if len(r["fires_new"]) > 1])
