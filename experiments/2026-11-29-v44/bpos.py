import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
D = decode.decode(sys.argv[1], True)
lo, hi = int(sys.argv[2]), int(sys.argv[3])
bs = [l for l in D["lifetimes"] if l["kind"] == "builder_bot"]
for r in range(lo, hi + 1):
    row = []
    for l in bs:
        if l["born"] > r or (l["died"] is not None and l["died"] <= r): continue
        p = (l["x"], l["y"])
        for q in l.get("path", []):
            if q[0] <= r: p = (q[1], q[2])
        row.append("%s%d:%d,%d" % (l["team"], l["id"] % 1000, p[0], p[1]))
    print(r, " ".join(sorted(row)))
