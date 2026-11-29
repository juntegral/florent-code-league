"""Summarize the v48 safety set (all.sh): per game our result, turns, win condition, collected Ti, TLE turns and slow
turns of our side (replay result), error lines (stderr + replay events of kind error/exception). python3 -I summ.py S G BOT"""
import collections, glob, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
S, G, BOT = sys.argv[1], sys.argv[2], sys.argv[3]
bad = 0
for f in sorted(glob.glob(os.path.join(S, G, "*-*-*.json"))):
    n = os.path.basename(f)[:-5]
    a, b, m = n.split("-")
    d = json.load(open(f))
    err = open(f[:-5] + ".err", errors="replace").read()
    e = len(re.findall(r"Traceback|Error|timed out|TIMEOUT|exceeded", err))
    D = decode.decode(f[:-5] + ".replay", True)
    res = D["result"]
    me = "A" if a == BOT else "B"
    kinds = collections.Counter(ev[1] for ev in D["events"])
    ex = sum(c for k, c in kinds.items() if "err" in str(k).lower() or "exc" in str(k).lower())
    tle = res.get("tle_turns", {}).get(me, 0)
    slow = res.get("slow_turns_5ms", {}).get(me, 0)
    bad += e + ex + tle
    r = "W" if d["winner"] == me else "L"
    print("%-20s %s%-4d %-19s ti=%5d/%-5d tle=%d slow5=%d maxus=%d err=%d ev_err=%d" % (
        n, r, d["turns"], d["win_condition"], d["%s_titanium_collected" % me.lower()],
        d["%s_titanium_collected" % ("b" if me == "A" else "a")], tle, slow, res.get("max_exec_us", {}).get(me, 0), e, ex))
print("error/timeout count:", bad)
