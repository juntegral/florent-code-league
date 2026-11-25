"""Our side's max exec time per unit turn (replay result max_exec_us, tools/replay/decode.py) in the upload-shaped reruns (up10 folders,
cpu.soft_us 5000, --tle 10) of the 35-game windows, per arm, and in the identity grids (soft_us 10^9, --tle 0) when the rows exist.
Machine numbers with local load mixed in (the reruns ran 2-3 games at a time next to other work): not a verdict.
  python3 -I experiments/2026-11-25-build-b1e3fix/cpu.py"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode
SC = os.path.join(os.path.dirname(os.environ.get("UP10", "")), "b1e3fix") if os.environ.get("UP10") else None
for arm in ("ring", "ringbase", "fold", "foldbase", "holdn"):
    vals = []
    for f in sorted(glob.glob(os.path.join(HERE, "runs_" + arm, "*.json"))):
        d = json.load(open(f)); gid = d["gid"]
        p = os.path.join(SC, arm, gid, "local.replay26")
        D = decode.decode(p, False)
        vals.append((D["result"]["max_exec_us"][d["seat"]], d["team"], d["map"]))
    vals.sort()
    print("%-9s games %d: our max us: median %d, max %d (%s %s)" % (arm, len(vals), vals[len(vals) // 2][0], vals[-1][0], vals[-1][1], vals[-1][2]))
for name in ("idref", "idbase20", "idring20", "idfold20", "idrelay20"):
    p = os.path.join(HERE, "rows_%s.jsonl" % name)
    if not os.path.isfile(p):
        continue
    m = []
    for ln in open(p):
        r = json.loads(ln)
        for seat, me in (("A", r["a"]), ("B", r["b"])):
            if "/id_" in me:
                m.append(r["replay"]["max_exec_us"][seat])
    print("%-10s %d games: our max us %d" % (name, len(m), max(m)))
