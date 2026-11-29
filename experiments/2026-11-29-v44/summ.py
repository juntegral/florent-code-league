"""v44 safety summary (scratch S from all.sh): per game (A-B-map) the result for v44, turns, win condition, stderr lines
matching Traceback/Error/time-out, the round my core died (core_destroyed losses), r150 connected Ti harvesters us/them
(experiments/2026-11-29-v35b/ledger.py, the lever).
  python3 -I experiments/2026-11-29-v44/summ.py S"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v35b"))
import ledger  # noqa: E402
S = sys.argv[1]
for js in sorted(glob.glob(os.path.join(S, "g", "*.json"))):
    a, b, m = os.path.basename(js)[:-5].split("-")
    me = "A" if a == "v44" else "B"
    j = json.load(open(js))
    res = "W" if j["winner"] == me else ("L" if j["winner"] else "D")
    err = sum(1 for ln in open(js[:-5] + ".err") if re.search(r"time ?out|exceed|TLE|Traceback|Error", ln, re.I))
    dead = j["turns"] if (res == "L" and j["win_condition"] == "core_destroyed") else "-"
    c = ledger.ledger(js[:-5] + ".replay", me)["c150"]
    print("%-22s v44=%s %s %4d %-16s err=%d coredead=%s c150=%s/%s" % (a + "-" + b + "-" + m, me, res, j["turns"],
          j["win_condition"], err, dead, c[0], c[1]))
