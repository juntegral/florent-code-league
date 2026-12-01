"""Review (docs/review-arg12c-2026-11-27.md): how long a C1' raider would carry its +20 scale (it self-destructs at the raid's
end, 15.7 B3). On the v28 C1 arm react runs (logs only): the round of the raid's end (core `pkg3 raid end` / `raid closed`, or
the raider leaving the workers), and whether it is after close = min(190, game end), the end of the ledger's scale term.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-review/raidlife.py > experiments/2026-11-27-c1p-review/raidlife_log.txt"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
END = re.compile(r"^V3CLOG r=(\d+) raid (end|closed) why=(\S+)|^DL pkg3 raid (end|closed) r(\d+) .*why=(\S+)")
print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-review/raidlife.py")
games = L.games()
ends, n, after, never = {}, 0, 0, 0
for gid, run in sorted(L.runs().items()):
    if games[gid]["holdout"]:
        continue
    pr = run["pairs"]["C1"]
    if pr.get("react_from") is None:
        continue
    dla = L.dl(os.path.join(L.wdir(gid), pr["arm_react"] + ".err"))
    nm = [rr for k, rr, who, u, xy, kv, rest in dla if k == "raid name"]
    if not nm:
        continue
    n += 1
    e = [(rr, kv.get("why")) for k, rr, who, u, xy, kv, rest in dla if k in ("raid end", "raid closed")]
    last = max([rr for k, rr, who, u, xy, kv, rest in dla] or [0])
    close = min(190, last)
    if e:
        ends.setdefault(e[0][1], []).append(e[0][0])
        after += e[0][0] > close
    else:
        never += 1
print("raids", n, "| no end line in the game:", never, "| end after close:", after)
for k, v in sorted(ends.items()):
    print("  why=%s: %d, rounds %s" % (k, len(v), sorted(v)))
