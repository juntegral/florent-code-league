"""Per arm summary of the runb10 runs (plain upload-shaped folders, --tle 10, soft_us 5000): games, first divergences from the server
replay (fidelity), REPORT-variant caught exceptions (V3ERR lines, V3 stats errors), our max exec us (plain and report). For ring: the
decision-log ring fires (chain.plan / ring) per game from the plain local replay, read with the folder's params.py (round of the fire,
map). For fold: games with a fold start is not counted here (foldstats of the b1e3fix build uses the same replays; not rerun).
  python3 -I experiments/2026-11-25-presend10/armcheck.py > experiments/2026-11-25-presend10/armcheck.txt"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as common
import dl_decode
UP10 = os.path.join(common.SCRATCH, "up10")
WORK = os.path.join(common.SCRATCH, "presend10")
for arm in ("base", "relay", "ring", "fold"):
    rs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "runs_%s" % arm, "*.json")))]
    same = sum(r["plain_first_divergence"] is None for r in rs)
    print("%-5s games %d | plain == server %d, report == server %d, plain == report divergence %d | V3ERR lines %d, V3 errors %d | max us plain %d (%s %s), report %d" % (
        arm, len(rs), same, sum(r["report_first_divergence"] is None for r in rs), sum(r["plain_first_divergence"] == r["report_first_divergence"] for r in rs),
        sum(len(r["v3err"]) for r in rs), sum(r["v3_errors_ours"] for r in rs), max(r["plain_max_us"] for r in rs),
        *[(r["team"], r["map"]) for r in rs if r["plain_max_us"] == max(x["plain_max_us"] for x in rs)][0], max(r["report_max_us"] for r in rs)))
    div = [(r["team"], r["map"], r["seat"], r["plain_first_divergence"]) for r in rs if r["plain_first_divergence"] is not None]
    if div:
        print("   diverged from the server record: %s" % div)
    if arm == "ring":
        fires = []
        for r in rs:
            loc = os.path.join(WORK, "ring", r["gid"], "plain.replay26")
            d = dl_decode.read(loc, os.path.join(UP10, "ring", "params.py"), r["seat"])
            f = sorted((x["round"], x["id"]) for x in d["lines"] if x["decision"] == "chain.plan" and x["method"] == "ring")
            fires.append((r["team"], r["map"], r["seat"], [q[0] for q in f]))
        print("   ring fires per game (round list): %d games with a fire: %s" % (sum(1 for f in fires if f[3]), [f for f in fires if f[3]]))
