"""Switch fires of v33r in local replays (fact): indicator dots of the decision-log colours of line.relink fix (215,120),
claim.backoff skip (216,40), claim.far_gate skip (217,40), line.relink build (215,40); only the side with the switch on
draws the first three (V32B has them off; relink build is drawn by both sides).
  python3 -I experiments/2026-11-29-v33r/fires.py REPLAY..."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
C = {(215, 120): "relink_fix", (216, 40): "backoff", (217, 40): "far_gate", (215, 40): "relink_build"}
tot = {}
for p in sys.argv[1:]:
    n = {}
    for t in decode.read_replay(p).get("turns", []):
        for u in t.get("updates", []):
            d = u.get("indicator_dot")
            if d and d.get("b") == 77:
                k = C.get((d.get("r"), d.get("g")))
                if k:
                    n[k] = n.get(k, 0) + 1
    for k, v in n.items():
        tot[k] = tot.get(k, 0) + v
    print(os.path.basename(p), " ".join("%s=%d" % kv for kv in sorted(n.items())))
print("total", " ".join("%s=%d" % kv for kv in sorted(tot.items())))
