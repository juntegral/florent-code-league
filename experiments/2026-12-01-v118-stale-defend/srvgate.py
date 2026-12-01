"""v118 (docs/build-v118-stale-defend-2026-12-01.md 5): the far-gate sign in every server game of the v116 hoard list
(inari / varanger left out, v116: by design) — how often our builders cross core box distance 14 <-> 15 (defend's "far"
gate, heal_radius 8 + 6), per map / seat / opponent / result.
  python3 -I srvgate.py HOARD.jsonl DEC_DIR"""
import collections
import json
import os
import sys


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    agg = collections.defaultdict(list)
    for r in rows:
        if r["map"] in ("inari", "varanger"):
            continue
        d = json.load(open(os.path.join(sys.argv[2], r["gid"] + ".json")))
        cx, cy = [c["pos"] for c in d["header"]["cores"] if c["team"] == r["seat"]][0]

        def db(x, y):
            return max(cx - x, 0, x - (cx + 1)) + max(cy - y, 0, y - (cy + 1))
        cross = 0
        for e in d["lifetimes"]:
            if e["team"] != r["seat"] or e["kind"] != "builder_bot":
                continue
            p = e.get("path") or []
            for a, b in zip(p, p[1:]):
                if {db(a[1], a[2]), db(b[1], b[2])} == {14, 15}:
                    cross += 1
        agg[(r["map"], r["seat"], r["opp"], r["res"])].append(cross)
    for k in sorted(agg):
        v = sorted(agg[k])
        print("%-10s %s %-12s %s n=%d cross14/15 %s" % (k[0], k[1], k[2], k[3], len(v), v))


if __name__ == "__main__":
    main()
