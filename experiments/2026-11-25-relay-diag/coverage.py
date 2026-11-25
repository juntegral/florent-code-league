"""Re-lay diagnosis, step 4 (estimates for the proposals, no code change): for each pair, could the same builder that saw
a dead tile of the chain vanish (lost, mapmem.py:270-274) also see the spike tile after the spike went (position within
builder vision r2 20 of the spike tile in rounds d..d+10)? That builder's memory would then know both (P-A below).
And: did a builder that evaluated H as cut (RC cut) see the spike tile in d..d+10 (P-B)? Upper bounds: being there is
not re-laying.
  python3 -I experiments/2026-11-25-relay-diag/coverage.py > experiments/2026-11-25-relay-diag/coverage.txt"""
import json, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect  # noqa: E402

R2 = 20


def main():
    P = [json.loads(l) for l in open(os.path.join(HERE, "out", "pairs.jsonl"))]
    lab = {(c["gid"], tuple(c["hxy"]), c["k"]): c["label"] for c in json.load(open(os.path.join(HERE, "out", "classified.json")))}
    pos = {}
    for gid in sorted(set(f["gid"] for f in P)):
        bl, core = collect.parse(os.path.join(collect.run.WORK, gid, "diag.err"))
        pos[gid] = {(r, num): p for r, i, num, p, evs in bl}
    ca = Counter()
    cb = Counter()
    by_label = defaultdict(Counter)
    for f in P:
        d = f["d"]
        sx, sy = f["spike"]
        seers = set(n for r, n, m, dead in f["lost_seen"] if dead)
        cut_eval = set(n for r, n, e in f["rc"] if "cut" in e)
        see_after = set()
        for (r, n), (x, y) in pos[f["gid"]].items():
            if d <= r <= d + 10 and (x - sx) ** 2 + (y - sy) ** 2 <= R2:
                see_after.add(n)
        a = bool(seers & see_after)
        b = bool(cut_eval & see_after)
        ca[a] += 1
        cb[b] += 1
        by_label[lab[(f["gid"], tuple(f["hxy"]), f["k"])]][(a, b)] += 1
    print("$ python3 -I experiments/2026-11-25-relay-diag/coverage.py")
    print("pairs", len(P))
    print("P-A same builder saw a dead tile vanish and is within r2 20 of the spike tile in d..d+10:", dict(ca))
    print("P-B a builder that evaluated H as cut is within r2 20 of the spike tile in d..d+10:", dict(cb))
    print("by first failing condition at d: (P-A, P-B) -> pairs")
    for k, v in sorted(by_label.items(), key=lambda kv: -sum(kv[1].values())):
        print("  %-72s %s" % (k, dict(v)))


if __name__ == "__main__":
    main()
