"""Print gauntlet run.py result lines (stdin or res.jsonl files) compactly. python3 -I pr.py [FILE ...]"""
import json, sys
src = [open(f) for f in sys.argv[1:]] or [sys.stdin]
for f in src:
    for l in f:
        if not l.startswith("{"):
            continue
        g = json.loads(l)
        if "cell" in g:
            print(g["bot"], g["cell"], g["seed"], g["winner"], g["cond"], g["turns"], "Ti", g["ti_us"], g["ti_them"],
                  "st", g.get("st_us"), g.get("st_them"), "hv", g.get("hv_us"), g.get("hv_them"), "tb/tle", g["our_tb"], g["our_tle"])
        else:  # rungames.py line: report the side named in argv? both
            print(g["A"], g["B"], g["seed"], "winner", g["winner"], g["turns"], g["cond"], "Ti", g["tiA"], g["tiB"],
                  "st", g.get("stA"), g.get("stB"), "tb", g["tracebacks"], g["tled"], g.get("errors"))
