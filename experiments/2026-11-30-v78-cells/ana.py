"""One replay, per team: harvesters (tile, born, died, killer kind nearby), buildings by kind, enemy buildings that
stood on / beside our ore tiles, mine kills, and per-100-round Ti collected / live harvesters.
  python3 -I experiments/2026-11-30-v78-cells/ana.py REPLAY [--kinds spike,sentinel,barrier] [--rmax 1000] [--team A]"""
import argparse, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rep")
ap.add_argument("--kinds", default="spike,sentinel,gunner,barrier,launcher,mine")
ap.add_argument("--rmax", type=int, default=1000)
ap.add_argument("--team", default=None, help="only list this team's building tiles")
a = ap.parse_args()
d = decode.decode(a.rep, with_entities=True)
life = d["lifetimes"]
life = list(life.values()) if isinstance(life, dict) else life
res = d["result"]
print("result", res["winner"], res["win_condition"], res["turns"],
      "Ti A/B", res.get("a_titanium_collected"), res.get("b_titanium_collected"))
rows = d["rounds"]
ks = [k for k in rows[0] if "titanium_collected" in str(k) or "harvest" in str(k)]
for r in list(range(50, len(rows), 100)) + [len(rows) - 1]:
    row = rows[r]
    print(" r%-4d" % r, " ".join("%s=%s" % (k, row[k]) for k in sorted(row) if any(s in k for s in ("titanium_collected", "harvesters", "builder_bots"))))
T = res["turns"]
kinds = a.kinds.split(",")
for t in "AB":
    hv = sorted([L for L in life if L["team"] == t and L["kind"] == "harvester"], key=lambda L: L["born"])
    print("team %s harvesters %d:" % (t, len(hv)), " ".join("(%d,%d)r%d-%s" % (L["x"], L["y"], L["born"], L["died"] or "") for L in hv))
    if a.team and t != a.team:
        continue
    for k in kinds:
        bs = sorted([L for L in life if L["team"] == t and L["kind"] == k and L["born"] <= a.rmax], key=lambda L: L["born"])
        if bs:
            print("  %s %d:" % (k, len(bs)), " ".join("(%d,%d)r%d-%s" % (L["x"], L["y"], L["born"], L["died"] or "") for L in bs[:60]))
mk = [e for e in d["events"] if e[1] == "mine"]
byid = {L["id"]: L for L in life}
print("mine events %d:" % len(mk), " ".join("r%d(%s,%s)%s%s" % (e[0], e[4] if len(e) > 4 else "?", e[5] if len(e) > 5 else "?",
                                                         byid.get(e[3], {}).get("team", "?"), byid.get(e[3], {}).get("kind", "?")[:4])
                                            for e in mk[:40]))
bb = [L for L in life if L["kind"] == "builder_bot"]
for t in "AB":
    xs = sorted([L for L in bb if L["team"] == t], key=lambda L: L["born"])
    print("builders %s %d:" % (t, len(xs)), " ".join("r%d-%s" % (L["born"], L["died"] or "") for L in xs[:40]))
