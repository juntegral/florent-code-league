"""The raider's unit id (`DL pkg3 raid start ... u<id>`) and its lifetime end in the replay (decode lifetimes): did the
self-destruct take the unit out at the logged round?  python3 -I experiments/2026-11-29-v33/sd_check.py S"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
S = sys.argv[1]
T = sys.argv[2] if len(sys.argv) > 2 else "v33log"
print("$ python3 -I experiments/2026-11-29-v33/sd_check.py %s" % " ".join(sys.argv[1:]))
for m in ("senja", "fano", "dovre", "hallands", "tjorn", "heimaey"):
    for seat in "AB":
        n = "%s_%s_%s_s1" % (T, m, seat)
        uid = None
        for l in open(os.path.join(S, "err", n + ".err")):
            mm = re.match(r"DL pkg3 raid start r\d+ \S+ u(\d+) ", l)
            if mm:
                uid = int(mm.group(1))
                break
        d = decode.decode(os.path.join(S, "rep", n + ".replay"), True)
        lf = [x for x in d["lifetimes"] if x["id"] == uid]
        print(n, "raider u%s" % uid, {k: lf[0][k] for k in ("team", "born", "died", "hp_last")} if lf else None)
