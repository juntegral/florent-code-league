#!/usr/bin/env python3
"""Posture switches of the focus team (layer 0 data only, no decoding):
  A. opening fixity: per map (version >= 606 and per version group), how many distinct values the opening measures take
     across games (first harvester round and tile class, corner spikes, launcher ladder, first spike round, builders r50).
     One value across many opponents = the opening does not read the opponent.
  B. within-map split, g4: on each map, games with and without a voltium harvester / a sentinel strike, against what the
     focus team could have seen before the switch (opponent class, F and O conn at r100, F lead in collected Ti at r100
     and r250, O builders reaching F's core d<=4 before r100, F cut1 before r100).
Usage: python3 -I experiments/focus-emperor/2026-11-22/posture.py > experiments/focus-emperor/2026-11-22/posture.txt"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layer0_tables as T  # noqa: E402


def opening_key(s):
    f3 = s["first3"][0] if s["first3"] else None
    return (s["first"].get("harvester_ti"), f3[2] if f3 else None, s["corner"], s["launch20"][0], s["launch20"][1],
            s["first"].get("spike"), s["builders"]["50"])


def main():
    print("command: python3 -I experiments/focus-emperor/2026-11-22/posture.py")
    pool, rows = T.load()
    print("== A. opening fixity: key = (first ti harvester round, its d_own, corner spikes r<=20, launchers r<=20, of them "
          "removed undamaged in 3 rounds, first spike round, builders r50)")
    for vg in ("g1 392-429", "g2 466-490", "g3 493-508", "g4 606-642"):
        for m in sorted(set(r["map"] for r in rows)):
            es = [r for r in rows if r["vg"] == vg and r["map"] == m]
            if not es:
                continue
            c = collections.Counter(opening_key(e["Fs"]) for e in es)
            top, n = c.most_common(1)[0]
            opps = len(set(e["opp"] for e in es))
            print("%-11s %-9s games %2d opponents %2d distinct keys %2d | most common %s in %d" % (vg, m, len(es), opps, len(c), top, n))
    print()
    print("== B. within-map split, g4: volt = F built a voltium harvester; strike = F sentinel within d<=4 of O core")
    for m in ("dovre", "hallands", "heimaey", "tjorn"):
        es = [r for r in rows if r["vg"] == "g4 606-642" and r["map"] == m]
        for lab, f in (("volt", lambda e: e["Fs"]["first"].get("harvester_volt") is not None),
                       ("strike", lambda e: e["Fs"]["strike_place"] is not None)):
            for val in (True, False):
                sub = [e for e in es if f(e) == val]
                if not sub:
                    continue
                print("%-9s %-6s %-5s n=%2d W %2d | opp %s | F/O c100 %s/%s c250 %s/%s | lead tc100 %s tc250 %s | O->F d4<100 %s | "
                      "F cut1<100 %s | O ammo_max %s | F hvo %s | F ti250 %s" % (
                          m, lab, val, len(sub), sum(e["won"] for e in sub),
                          ",".join("%s(%d)" % (e["opp"][:8], e["rank"]) for e in sub),
                          T.med([e["Fs"]["conn"]["100"] for e in sub]), T.med([e["Os"]["conn"]["100"] for e in sub]),
                          T.med([e["Fs"]["conn"]["250"] for e in sub]), T.med([e["Os"]["conn"]["250"] for e in sub]),
                          T.med([e["Fs"]["tc"]["100"] - e["Os"]["tc"]["100"] for e in sub]),
                          T.med([e["Fs"]["tc"]["250"] - e["Os"]["tc"]["250"] for e in sub]),
                          T.share([(e["Os"]["reach"]["4"] or 9999) < 100 for e in sub]),
                          T.share([(e["Fs"]["cut1"] or 9999) < 100 for e in sub]),
                          T.med([e["Os"]["ammo_max"] for e in sub]), T.med([e["Fs"]["first"].get("harvester_volt") for e in sub]),
                          T.med([e["Fs"]["ti"]["250"] for e in sub])))
        print()


if __name__ == "__main__":
    main()
