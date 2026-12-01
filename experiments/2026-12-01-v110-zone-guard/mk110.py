"""v110 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with guard.zone MAPCFG overrides appended.
  python3 -I mk110.py BASEDIR OUTROOT ARM ...      (OUTROOT/ARM is (re)made)
Arms (docs/build-v110-zone-guard-2026-12-01.md):
  Z  guard.zone (100, 6, 10, 6, 1) on the eight target maps, both seats (per-seat keys "<map>@x,y"); first code (mines on
     any intruder) - dropped after fano A clk69 (W -> L, 16 spends from r8)
  Z2 guard.zone (100, 6, 30, 4, 1): keep 30, cap 4; mines only on an urgent intruder (zguard.py of the commit; with
     ZG_SRC=bots/v15 set, that zguard.py is copied into the arm folder) - dropped after fano A RUSHT seed 1 (W -> L)
  Z3 = Z2 values; the spends keep the threat R* while a turret threat is seen, and place is off during it (zguard.py of
     the commit)
  Z4 guard.zone (100, 6, 30, 4, 2): Z3 + one guard per intruder (up to 2) + the build round in the score (research doc
     docs/grid-games-research-2026-12-01.md 2 / 7; zguard.py of the commit)
  Z5 guard.zone (100, 6, 30, 4, 2, 3, 2): Z4 with only the spike stands that touch two or more of my tiles (one healer
     cannot outlast them; docs/nypc-2nd-analysis-2026-12-01.md 1). With m 1 the code is Z4's.
  Z4 / Z5 folders were broken (builder.py of the base folder without the zg_asg state: every guard turn raised and was
     swallowed by the turn guard) - their games are void. Z6 = Z4 and Z7 = Z5 with builder.py copied too (ZG_SRC).
  Z8 = Z7 + busy_walk 0 (a builder with its own task never walks for the guard)
  Z9 = Z8 values + track.share (100, 3) on the same seats (the core shares the intruder it sees; zguard adds the board's
     intruders and keeps only the tiles foetrack.cands says they head to); built from a fresh mkup of the merged code
  Z10 = Z8 values, code with no guard spike within Chebyshev 2 of my core block (CORE_BAND; samso A diagnosis)
  Z11 = Z10 + track.share (100, 3)  (Z10 / Z11 built from a fresh mkup of the merged code: python3 -I mkup.py UP2 --src
     bots/v15; python3 -I mk110.py UP2/v75 UP Z10 Z11)
  Z12 = Z11, code where only a spare builder (no task and its last turn idle or guarding) walks / holds for the guard
  Z13 = Z12, code with a one-step greedy walk, at most 40 threatened tiles and no guard once the turn used 4 ms
     (Z7 hallands B CUTT 156 and Z12 hallands B puppet 187 turns over the 10 ms limit)
  S0 = Z13 with cap 0 (no guard spike or mine; only the spare builders' walk / hold) - samso A check
  Z14 = Z13 on the merged base after v81 (v106 unspike.trunk on hallands B); base folder n75 = mkup of that code
The sealed maps (inari, oresund, varanger) are not touched."""
import os
import shutil
import sys

CORE = {"andoya": ((2, 5), (20, 5)), "fano": ((3, 3), (11, 11)), "gotland": ((2, 2), (32, 32)),
        "hallands": ((1, 1), (28, 28)), "heimaey": ((3, 5), (21, 13)), "samso": ((3, 5), (21, 19)),
        "sognefjord": ((2, 11), (32, 11)), "tjorn": ((3, 13), (17, 13))}   # from v104 mk104.py (mapid_build.board)
VAL = {"Z": (100, 6, 10, 6, 1), "Z2": (100, 6, 30, 4, 1), "Z3": (100, 6, 30, 4, 1), "Z4": (100, 6, 30, 4, 2), "Z5": (100, 6, 30, 4, 2, 3, 2), "Z6": (100, 6, 30, 4, 2), "Z7": (100, 6, 30, 4, 2, 3, 2), "Z8": (100, 6, 30, 4, 2, 3, 2, 0), "Z9": (100, 6, 30, 4, 2, 3, 2, 0),
       "Z10": (100, 6, 30, 4, 2, 3, 2, 0), "Z11": (100, 6, 30, 4, 2, 3, 2, 0), "Z12": (100, 6, 30, 4, 2, 3, 2, 0),
       "Z13": (100, 6, 30, 4, 2, 3, 2, 0), "S0": (100, 6, 30, 0, 2, 3, 2, 0), "Z14": (100, 6, 30, 4, 2, 3, 2, 0)}
EXTRA = {"Z9": {"track.share": (100, 3)}, "Z11": {"track.share": (100, 3)}, "Z12": {"track.share": (100, 3)},
         "Z13": {"track.share": (100, 3)}, "S0": {"track.share": (100, 3)}, "Z14": {"track.share": (100, 3)}}   # merged code (foetrack): build Z9 from a fresh mkup of the merged bots/v15


def text(name, cells=None):
    s = "\n# v110 arm %s (experiments/2026-12-01-v110-zone-guard/mk110.py)\n" % name
    for m, (a, b) in CORE.items():
        for seat, c in (("A", a), ("B", b)):
            if cells is not None and "%s:%s" % (m, seat) not in cells:
                continue
            k = "%s@%d,%d" % (m, c[0], c[1])
            s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (k, k, dict({"guard.zone": VAL[name]},
                                                                                **EXTRA.get(name, {})))
    return s


def main():
    base, out = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        d = os.path.join(out, a)
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(base, d)
        if os.environ.get("ZG_SRC"):
            for f in ("zguard.py", "builder.py", "params.py", "deny.py"):
                shutil.copy(os.path.join(os.environ["ZG_SRC"], f), os.path.join(d, f))
        open(os.path.join(d, "mapcfg.py"), "a").write(text(a))
        print(a, d)


if __name__ == "__main__":
    main()
