"""Item 1 (identity) of argument 13's material from the runs of run13.py: PKG4 upload folder (pkg4, 643c39ad7441aeeb) on the record puppet of each of the 70 server
games of window v29 vs the server game (first divergence, rerun once when not None, result, rounds, CPU, V3ERR), the log copy pkg4log vs the server game and
vs the pkg4 run; the fresh v20 sample (56 games): BASE26 + MARK (off) vs the server game = the inclusion condition of 14.4 (finished, readable map, held-out
filter, identical local re-run), baselog vs the server game. Per opponent, per ticket.
  python3 -I experiments/2026-11-27-arg13-material/ident13.py > experiments/2026-11-27-arg13-material/ident13_log.txt"""
import json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common13 as common  # noqa: E402
from lib13 import table, med  # noqa: E402

print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg13-material/ident13.py > experiments/2026-11-27-arg13-material/ident13_log.txt\n")
OPPS = ["EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus"]
for which, key in (("v29", "identity_pkg4"), ("fresh", "identity_off")):
    gs, _ = common.load13(which)
    rows = []
    for g in gs:
        p = os.path.join(HERE, "runs_" + which, g["gid"] + ".json")
        if os.path.isfile(p):
            rows.append((g, json.load(open(p))))
    print("## %s: %d games listed, runs recorded %d, errors %d, held-out %d, forbidden-map %d\n" % (
        which, len(gs), len(rows), sum(1 for g, j in rows if j.get("error")), sum(1 for g in gs if g["holdout"]), sum(1 for g in gs if g["map"] in common.SEEN_FORBID)))
    out = []
    groups = [("all", lambda g: True)] + [(o, (lambda o: lambda g: g["team"] == o)(o)) for o in OPPS]
    for name, f in groups:
        sel = [(g, j) for g, j in rows if f(g) and not j.get("error")]
        if not sel:
            continue
        ids = [j[key] for g, j in sel]
        first_ok = sum(1 for i in ids if i[0]["first_divergence"] is None)
        rerun = sum(1 for i in ids if len(i) > 1)
        final_ok = sum(1 for i in ids if i[-1]["first_divergence"] is None)
        same = sum(1 for i in ids if i[-1]["first_divergence"] is None and i[-1]["result"][0] == i[-1]["result"][1] and i[-1]["rounds"][0] == i[-1]["rounds"][1])
        if which == "v29":
            first_div = sum(1 for g, j in sel if j["identity_pkg4log"].get("first_run_divergence_vs_server") is not None)
            log_srv = sum(1 for g, j in sel if j["identity_pkg4log"]["first_divergence_vs_server"] is None)
            log_pkg = sum(1 for g, j in sel if j["identity_pkg4log"]["first_divergence_vs_pkg4"] is None)
        else:
            log_srv = sum(1 for g, j in sel if j["identity_baselog"]["first_divergence_vs_server"] is None)
            log_pkg = "-"
            first_div = "-"
        tle = sum(i[-1]["cpu"]["tle"] for i in ids)
        v3 = sum(i[-1]["v3err"] for i in ids)
        p99 = [i[-1]["cpu"]["p99"] for i in ids]
        mx = [i[-1]["cpu"]["max"] for i in ids]
        out.append((name, len(sel), first_ok, rerun, final_ok, same, log_srv, log_pkg, first_div, tle, v3, med(p99), max(p99), max(mx)))
    print(table(("group", "games", "first run: first divergence none", "reruns needed", "final: none", "result and rounds same",
                 "log copy = server" if which == "v29" else "baselog (+LOG) = server", "log copy = pkg4 run" if which == "v29" else "-", "log copy first run diverged (then identical on rerun)" if which == "v29" else "-", "timed-out turns",
                 "V3ERR lines", "per-game p99 us median", "p99 max", "single turn max us"), out))
    bad = [(g["gid"][:8] + g["gid"][-2:], g["team"], g["map"], j[key][-1]["first_divergence"], j[key][-1]["diff"]) for g, j in rows if not j.get("error") and j[key][-1]["first_divergence"] is not None]
    print("\ngames with a divergence in the final run: %d %s\n" % (len(bad), bad))
    print("per ticket (match id prefix): games, identity none")
    bt = defaultdict(lambda: [0, 0])
    for g, j in rows:
        if j.get("error"):
            continue
        bt[(g["match_id"][:8], g["team"])][0] += 1
        bt[(g["match_id"][:8], g["team"])][1] += j[key][-1]["first_divergence"] is None
    print(table(("ticket", "opponent", "games", "identity none"), [(k[0], k[1], v[0], v[1]) for k, v in sorted(bt.items(), key=lambda x: (x[0][1], x[0][0]))]))
    print()
