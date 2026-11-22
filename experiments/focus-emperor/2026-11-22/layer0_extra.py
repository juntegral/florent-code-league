#!/usr/bin/env python3
"""Layer 0 additions over layer0_games.jsonl (no decoding):
  A. spend in p3 (r251-500) and p4 (r501-end) and stored titanium, only games that ran 1000 rounds, by version group and map
     (the medians of layer0_tables.txt mix in games that ended early).
  B. repeat check: games of the focus team against the same opponent team AND the same opponent version on the same map
     and the same seat, with different focus versions; are the layer-0 measures identical? (a sign of a deterministic bot
     whose behaviour on that map did not change between the versions). Opponent version from ops/features (top level).
  C. builders alive at r250 and harvesters built, by map, g4.
Usage: python3 -I experiments/focus-emperor/2026-11-22/layer0_extra.py > experiments/focus-emperor/2026-11-22/layer0_extra.txt"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import layer0_tables as T  # noqa: E402

KEYS = ("builders", "first", "first3", "corner", "conn", "tc", "ti", "volt", "strike_place", "cut1", "reach")


def main():
    print("command: python3 -I experiments/focus-emperor/2026-11-22/layer0_extra.py")
    pool, rows = T.load()
    full = [r for r in rows if r["rounds"] >= 1000]
    print("== A. games that ran 1000 rounds: spend p3 / p4 (F/O medians) and F stored titanium r500 / end")
    for vg in sorted(set(r["vg"] for r in rows)):
        for m in sorted(set(r["map"] for r in full)):
            es = [r for r in full if r["vg"] == vg and r["map"] == m]
            if not es:
                continue
            cells = []
            for ph in ("p3", "p4"):
                tot = lambda s: sum(s["spend"][ph].values())  # noqa: E731
                cells.append("%s %s/%s" % (ph, T.med([tot(e["Fs"]) for e in es]), T.med([tot(e["Os"]) for e in es])))
                cells.append("%s eco %s spike %s builder %s action %s" % (
                    ph, *[T.med([e["Fs"]["spend"][ph][c] for e in es]) for c in ("eco", "spike", "builder", "action")]))
            print("%-11s %-9s n=%2d W %2d | %s | F ti r500 %s end %s | F tc end %s vs O %s" % (
                vg, m, len(es), sum(e["won"] for e in es), " | ".join(cells), T.med([e["Fs"]["ti"]["500"] for e in es]),
                T.med([e["Fs"]["ti_end"] for e in es]), T.med([e["Fs"]["tc_end"] for e in es]),
                T.med([e["Os"]["tc_end"] for e in es])))
    print()
    print("== B. repeat check: same opponent team + opponent version + map + seat, different focus versions")
    ov = {}
    for r in rows:
        mid, n = r["gid"].rsplit("_", 1)
        d = json.load(open(os.path.join(ROOT, "ops", "features", "%s_%s.json" % (mid, n))))
        F = pool[r["gid"]]["F"]
        O = "B" if F == "A" else "A"
        ov[r["gid"]] = (d["teams"][O]["team_id"], d["teams"][O]["version"], F, d.get("seed"))
    groups = collections.defaultdict(list)
    for r in rows:
        tid, v, F, seed = ov[r["gid"]]
        groups[(tid, v, r["map"], F)].append(r)
    same = diff = 0
    lines = []
    for k, es in sorted(groups.items(), key=lambda kv: kv[0][2]):
        vers = sorted(set(e["ver"] for e in es))
        if len(vers) < 2:
            continue
        sig = {}
        for e in es:
            sig.setdefault(json.dumps({x: e["Fs"][x] for x in KEYS}, sort_keys=True), []).append((e["ver"], e["won"], e["gid"][:8]))
        n_sig = len(sig)
        ident_pairs = sum(1 for v in sig.values() if len(set(x[0] for x in v)) >= 2)
        same += 1 if ident_pairs else 0
        diff += 0 if ident_pairs else 1
        lines.append("%-9s opp %-22s v%-4s seat %s | games %d focus versions %s | distinct signatures %d | %s" % (
            k[2], es[0]["opp"][:22], k[1], k[3], len(es), vers, n_sig,
            " / ".join(",".join("v%d%s" % (x[0], "W" if x[1] else "L") for x in v) for v in sig.values())))
    for ln in lines:
        print(ln)
    print("groups with >= 2 focus versions: %d; with an identical signature across >= 2 focus versions: %d; none: %d" % (
        same + diff, same, diff))
    print("(seeds: the feature file's seed differs per game; an identical signature with different seeds says the seed did "
          "not change these measures)")
    print()
    print("== C. g4 by map: F builders alive r100 / r250, builders placed p2 / p3, harvesters built (medians)")
    for m in sorted(set(r["map"] for r in rows)):
        es = [r for r in rows if r["vg"] == "g4 606-642" and r["map"] == m]
        if es:
            print("%-9s n=%2d b100 %s b250 %s placed p2 %s p3 %s harvesters built %s alive r250 %s r500 %s" % (
                m, len(es), T.med([e["Fs"]["builders"]["100"] for e in es]), T.med([e["Fs"]["builders"]["250"] for e in es]),
                T.med([e["Fs"]["builders_placed"].get("p2", 0) for e in es]),
                T.med([e["Fs"]["builders_placed"].get("p3", 0) for e in es]), T.med([e["Fs"]["harv_built"] for e in es]),
                T.med([e["Fs"]["harv_alive"]["250"] for e in es]), T.med([e["Fs"]["harv_alive"]["500"] for e in es])))


if __name__ == "__main__":
    main()
