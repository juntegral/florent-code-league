"""Review (docs/review-arg12c-2026-11-27.md): worker numbers. The C1' raider takes one of the n_max = 6 numbers
(bots/v15/params.py:203, core_unit.py:653). In the v28 C1-off counterfactual react runs (V3CORE samples, logs only):
per game, the first round with 5 and with 6 workers alive, and whether the squad (sq=) was non-empty or a 6th was alive in
[r_name, 190] and over the whole game. Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-review/nslots.py > experiments/2026-11-27-c1p-review/nslots_log.txt"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
CORE = re.compile(r"^V3CORE .* sq=\[([^\]]*)\] .* r=(\d+) .* workers=\[([^\]]*)\]")


def ints(s):
    return [int(x) for x in s.replace(" ", "").split(",") if x != ""]


print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-review/nslots.py")
games = L.games()
n = five190 = six190 = sixall = sq190 = 0
for gid, run in sorted(L.runs().items()):
    if games[gid]["holdout"]:
        continue
    pr = run["pairs"]["C1"]
    if pr.get("react_from") is None:
        continue
    eb = os.path.join(L.wdir(gid), pr["cf_react"] + ".err")
    s = []
    for ln in open(eb, errors="replace"):
        m = CORE.match(ln)
        if m:
            s.append((int(m.group(2)), len(ints(m.group(3))), len(ints(m.group(1)))))
    n += 1
    five190 += any(k >= 5 for r, k, q in s if r <= 190)
    six190 += any(k >= 6 for r, k, q in s if r <= 190)
    sixall += any(k >= 6 for r, k, q in s)
    sq190 += any(q > 0 for r, k, q in s if r <= 190)
print("C1-off counterfactual games", n, "| >= 5 workers by r190:", five190, "| 6 workers by r190:", six190, "| 6 workers ever:", sixall, "| squad non-empty by r190:", sq190)
