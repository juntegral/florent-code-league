"""v107 arms: a copy of an upload folder (BASE) with MAPCFG overrides appended to its mapcfg.py (mk103.py's method).
  python3 -I mk107.py BASEDIR OUTROOT ARM ...        (OUTROOT/ARM is (re)made)
  python3 -I mk107.py --write ARM ...                (append the arms' overrides to bots/v15/mapcfg.py)
land.deny seat entries: ((core), ((x, y, kind, give_up[, gate]), ...), {"n": builder, "from": r, "keep": t}).
Tiles from experiments/2026-12-01-expansion-targets/targets.json (docs/expansion-targets-2026-12-01.md)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ARMS = {
    # tjorn seat B (core (17,13)): barrier on the 1-wide corridor (0,4) to the enemy's north-corner Ti ores
    # (TF x=0 line r45-63, Merch r41, O(1) r48, Fable r51; our arrival r37 model). give_up 70.
    "TB2": ("tjorn", {"land.deny": (300, ((17, 13), ((0, 4, "b", 70),), {"n": 2}))}),
    "TB3": ("tjorn", {"land.deny": (300, ((17, 13), ((0, 4, "b", 70),), {"n": 3}))}),
    # tjorn seat B v Clankers (their x=0 line is built before (0,4) can be barred): spikes beside that line, (1,8) / (1,6)
    # (targets.json tjorn|Clankers #4 / #5: deadline r37 / r39, arrival r32 / r34, in time 68/68, 77-78 % of r<200 income)
    "TBC": ("tjorn", {"land.deny": (300, ((17, 13), ((1, 6, "s", 90), (1, 8, "s", 90)), {"n": 2}))}),
    # both: the barrier first, then the spikes
    "TBX": ("tjorn", {"land.deny": (300, ((17, 13), ((0, 4, "b", 70), (1, 6, "s", 90), (1, 8, "s", 90)), {"n": 2}))}),
    # gated: the tiles dropped once an enemy sentinel is known (TF's signature on tjorn B: a thrown sentinel (14,10) r9;
    # TF puppets: builder 2 away from home lost tf77 / tfx (TB2 W->L), base builder 2 holds TF to 1,130 Ti)
    "TBCg": ("tjorn", {"land.deny": (300, ((17, 13), ((1, 6, "s", 90, "nosent"), (1, 8, "s", 90, "nosent")), {"n": 2}))}),
    "TBXg": ("tjorn", {"land.deny": (300, ((17, 13), ((0, 4, "b", 70, "nosent"), (1, 6, "s", 90, "nosent"),
                                                       (1, 8, "s", 90, "nosent")), {"n": 2}))}),
    # late start: the spikes cut a line already built (the share of r<200 left), so builder 2 first plays the opening
    # (TBX lost CUTT s1 W->L with builder 2 leaving at r14); from r60 / r90
    "TBC60": ("tjorn", {"land.deny": (300, ((17, 13), ((1, 6, "s", 200, "nosent"), (1, 8, "s", 200, "nosent")),
                                            {"n": 2, "from": 60}))}),
    "TBC90": ("tjorn", {"land.deny": (300, ((17, 13), ((1, 6, "s", 220, "nosent"), (1, 8, "s", 220, "nosent")),
                                            {"n": 2, "from": 90}))}),
    # TBC behind Clankers' signature: builder 2 leaves home only once it knows an enemy turret on (11,16) / (12,17) (both
    # Clankers v78 puppets spike there r13 / r16; TF r6-11 spikes (9,16) / (8,17); RUSHT / CUTT ?), by r30 / r40
    "TBCt": ("tjorn", {"land.deny": (300, ((17, 13), ((1, 6, "s", 120, "nosent"), (1, 8, "s", 120, "nosent")),
                                           {"n": 2, "gate_tur": (30, ((11, 16), (12, 17)))}))}),
    "TBCt40": ("tjorn", {"land.deny": (300, ((17, 13), ((1, 6, "s", 120, "nosent"), (1, 8, "s", 120, "nosent")),
                                             {"n": 2, "gate_tur": (40, ((11, 16), (12, 17)))}))}),
    # tjorn seat A (core (3,13)): the mirror tile (21,4)
    "TA2": ("tjorn", {"land.deny": (300, ((3, 13), ((21, 4, "b", 70),), {"n": 2}))}),
    "TA3": ("tjorn", {"land.deny": (300, ((3, 13), ((21, 4, "b", 70),), {"n": 3}))}),
    # tjorn seat A v Clankers: spikes beside the enemy's x=21 line, (20,6) / (20,8), by builder 0 once its scripted order
    # (Clankers' seat-A order, to r70; it ends at (18,15)) is over: cuts a line already built (targets "cut" share)
    "TAC": ("tjorn", {"land.deny": (300, ((3, 13), ((20, 6, "s", 160), (20, 8, "s", 160)), {"n": 0}))}),
    # fano seat B (core (11,11)): barrier on Clankers' centre ore (11,5) (their r78; our arrival r13)
    "FB2": ("fano", {"land.deny": (300, ((11, 11), ((11, 5, "b", 90),), {"n": 2}))}),
    "FA2": ("fano", {"land.deny": (300, ((3, 3), ((4, 10, "b", 90),), {"n": 2}))}),
    # fano v TF (targets.json fano|TF #1: spike beside TF's first line, deadline r18, value 70 % of its r<200 income)
    "FBT": ("fano", {"land.deny": (300, ((11, 11), ((3, 7, "s", 40),), {"n": 2}))}),
    "FAT": ("fano", {"land.deny": (300, ((3, 3), ((12, 8, "s", 40),), {"n": 2}))}),
    # fano v Clankers (#4: spike (7,3)/(8,12) dl r14, then the centre-ore barrier)
    "FBC2": ("fano", {"land.deny": (300, ((11, 11), ((7, 3, "s", 40), (11, 5, "b", 90)), {"n": 2}))}),
    "FAC2": ("fano", {"land.deny": (300, ((3, 3), ((8, 12, "s", 40), (4, 10, "b", 90)), {"n": 2}))}),
}


def line(arm):
    m, d = ARMS[arm]
    return "\n# v107 arm %s (experiments/2026-12-01-v107-deny/mk107.py)\nMAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (
        arm, m, m, d)


if __name__ == "__main__":
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        for arm in sys.argv[2:]:
            s = open(p).read()
            assert "v107 arm %s " % arm not in s
            open(p, "a").write(line(arm))
            print("wrote", arm, ARMS[arm])
    else:
        base, out = sys.argv[1], sys.argv[2]
        arms = sys.argv[3:]
        name = "_".join(arms) if len(arms) > 1 else arms[0]
        dst = os.path.join(out, name)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        for arm in arms:
            open(os.path.join(dst, "mapcfg.py"), "a").write(line(arm))
        print(name, [ARMS[a] for a in arms])
