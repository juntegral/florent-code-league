"""Games whose plain folder run left the server game (fidelity first_divergence not null: the server CPU budget decides a branch) but whose diagnostic copy
run equals the server game (log_fidelity null): replace runs/<gid>.json "dl" by the DL lines read from the diagnostic copy's replay (which equals the server
game), and mark dl_source. Games where neither run equals the server game keep the plain lines and are listed as unreliable after the divergence.
  python3 -I experiments/2026-11-25-arg9-material/fixdl.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common9 as common
import dl_decode
HERE = common.HERE
print("$ python3 -I experiments/2026-11-25-arg9-material/fixdl.py")
for f in sorted(os.listdir(os.path.join(HERE, "runs"))):
    p = os.path.join(HERE, "runs", f); r = json.load(open(p))
    if r.get("refused") or "fidelity" not in r:
        continue
    fd = r["fidelity"]["first_divergence"]
    lf = r.get("log_fidelity_first_divergence", "n/a")
    if fd is None or r.get("dl_source"):
        continue
    W = os.path.join(common.WORK9, r["gid"])
    if lf is None and os.path.isfile(os.path.join(W, "armlog.replay26")):
        d = dl_decode.read(os.path.join(W, "armlog.replay26"), common.PARAMS9[r["arm"]], r["seat"])
        r["dl_plain_n"] = len(r["dl"])
        r["dl"] = [[x["turn"], x["round"], x["unit"], x["id"], [x["x"], x["y"]], x["decision"], x["method"], x["chosen"]] for x in sorted(d["lines"], key=lambda x: (x["turn"], x["id"]))]
        r["dl_source"] = "armlog copy (plain run diverged at %s)" % fd
        json.dump(r, open(p, "w"), indent=1)
        print(r["gid"][:8], r["gid"][-1], r["arm"], r["team"], r["map"], "plain div", fd, "log div", lf, "-> DL from armlog copy:", len(r["dl"]), "lines (plain had %d)" % r["dl_plain_n"])
    else:
        r["dl_source"] = "plain, UNRELIABLE after round %s (plain diverged; log copy %s)" % (fd, lf)
        json.dump(r, open(p, "w"), indent=1)
        print(r["gid"][:8], r["gid"][-1], r["arm"], r["team"], r["map"], "plain div", fd, "log div", lf, "-> plain DL kept, unreliable after the divergence")
