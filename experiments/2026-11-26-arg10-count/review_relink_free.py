"""Review of selection-argument-10 (independent reviewer, first round), follow-up of review_relink_fate.py: at the base
re-link reopens that no builder planned, how many of the core's workers were outside the strike squad and the pulsers?
dec_claim.assign gives open ores only to workers not busy, not pulsing, not culled, not in the squad (bots/v15/dec_claim.py
:293-317). The core's V3CORE line (every 10 rounds, bots/v15/core_unit.py:687) prints workers, sq (squad) and pulsers;
the line at or before the reopen round is used. Same reopen set as review_relink_fate.py (v20 holdn window, distinct
(game, ore, round), H alive and cut at the reopen round, truth).
  python3 -I experiments/2026-11-26-arg10-count/review_relink_free.py > experiments/2026-11-26-arg10-count/review_relink_free_log.txt"""
import ast, collections, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
import review_relink_fate as F  # noqa: E402
RC = re.compile(r"^V3CORE .* ph=(\d+) sq=(\[[^\]]*\]) .* r=(\d+) .* pulsers=(\[[^\]]*\]) workers=(\[[^\]]*\])")


def work(g):
    rows = [x for x in F.work(g) if x["hid"] is not None]
    err = os.path.join(c10.SS, g["gid"], "tasklog.err")
    core = []
    for ln in open(err, errors="replace"):
        m = RC.match(ln)
        if m:
            ph, sq, r, pu, wk = m.groups()
            core.append((int(r), int(ph), set(ast.literal_eval(sq)), set(ast.literal_eval(pu)), set(ast.literal_eval(wk))))
    core.sort()
    for x in rows:
        prev = [c for c in core if c[0] <= x["r"]]
        if not prev:
            x["core"] = None
            continue
        r, ph, sq, pu, wk = prev[-1]
        x["core"] = dict(r=r, ph=ph, n_workers=len(wk), n_squad=len(sq & wk), n_pulse=len(pu & wk),
                         n_free_upper=len(wk - sq - pu))
    return rows


def main():
    gs = c10.holdn()
    with Pool(4) as pool:
        rows = [x for xs in pool.map(work, gs) for x in xs]
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/review_relink_free.py\n")
    print("H alive and cut at the reopen round: %d" % len(rows))
    for planned in (True, False):
        xs = [x for x in rows if (x["plan"] is not None) == planned and x["core"] is not None]
        print("\nplanned within 40 = %s: %d" % (planned, len(xs)))
        print("  core phase (ph) at the reopen:", dict(collections.Counter(x["core"]["ph"] for x in xs).most_common()))
        print("  workers outside squad and pulsers (upper bound on free workers; busy claims not removed):",
              dict(sorted(collections.Counter(x["core"]["n_free_upper"] for x in xs).items())))
        print("  squad size / workers:", sorted((x["core"]["n_squad"], x["core"]["n_workers"]) for x in xs))
    print("\nreopen round <= 150 and not planned within 40: %d of %d (alive, cut)" % (
        sum(1 for x in rows if x["plan"] is None and x["r"] <= 150), sum(1 for x in rows if x["r"] <= 150)))


if __name__ == "__main__":
    main()
