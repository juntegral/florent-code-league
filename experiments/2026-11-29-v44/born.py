import os, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
D = decode.decode(sys.argv[1], True)
lo, hi = int(sys.argv[2]), int(sys.argv[3])
skip = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else set()
for l in sorted(D["lifetimes"], key=lambda l: (l["born"] or 0)):
    if lo <= (l["born"] or 0) <= hi and l["kind"] not in skip:
        print("b%3s d%4s %s %-10s (%2d,%2d) dir=%s" % (l["born"], l["died"], l["team"], l["kind"], l["x"], l["y"], l["dir"]))
