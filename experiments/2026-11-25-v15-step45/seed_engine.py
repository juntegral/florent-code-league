#!/usr/bin/env python3
"""The three SHIP3D seed pairs that still differ (seed_test.txt): for each, the first round where our team's numbers
differ (tools/replay/branch.py state_rows: titanium, Voltium, ammo, units, buildings, core HP), the first round where our
entities differ with the ids left out (kind, tile, HP, direction), and the rounds our core converted Voltium in each game
(our first differing action, run_seed45.py).
  python3 -I seed_engine.py WORK_DIR"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import branch  # noqa: E402

W = sys.argv[1]
for ent in ("ship3d", "ship3d_dft"):
    for mp, s in (("senja", "2"), ("senja", "3"), ("dovre", "2")):
        p1, p2 = (os.path.join(W, "%s_%s_%s.replay26" % (ent, mp, x)) for x in ("1", s))
        a, _ = branch.state_rows(p1)
        b, _ = branch.state_rows(p2)
        num = ent_r = None
        for r in range(min(len(a), len(b))):
            if num is None:
                d = [(k, a[r]["A"][k], b[r]["A"][k]) for k in branch.ROW_KEYS if a[r]["A"][k] != b[r]["A"][k]]
                if d:
                    num = (r, d)
            if ent_r is None:
                ea = sorted(v for v in a[r]["ents"].values() if v[-1] == "A")
                eb = sorted(v for v in b[r]["ents"].values() if v[-1] == "A")
                if ea != eb:
                    ent_r = r
        conv = []
        for p in (p1, p2):
            sc = branch.build_script(p, check_holdout=False)
            conv.append(sorted(int(r) for r, u in sc["teams"]["A"].items() for acts in u.values() for v in acts
                               if v[0] == "convert"))
        print("%-10s %-6s seed 1 vs %s: our numbers first differ at row %s %s; our entities (no ids) first differ at row "
              "%s; core converts only in seed 1 %s, only in seed %s %s" % (
                  ent, mp, s, num[0] if num else None, num[1] if num else "", ent_r,
                  sorted(set(conv[0]) - set(conv[1]))[:4], s, sorted(set(conv[1]) - set(conv[0]))[:4]))
