"""v100 arms (docs/build-v100-senja-a-tf-2026-12-01.md): a copy of an upload folder (BASE, bots/arch/mk.py of bots/v15)
with MAPCFG overrides appended to its mapcfg.py.
  python3 -I mk100.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk100.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
senja seat A (core (18,3)) v TF: TF's builder seals its side of the y12-13 gap (spike (22,13) r12, barrier (23,13) r14,
launcher (21,14) r16) and the launcher throws two builders onto (18,10) at r17 and r20 (server v60-v69 16 of 16 games,
local V75 v the tf68 puppet r165 core loss = the server's r164). land.mines seat option "post" (landmine._post): the land
builder (1) walks fixed waypoints to (19,10) (beside (18,10), sees (22,13) and (21,14)); a seal tile with an enemy
barrier / turret by r16 turns the post on: (18,10) is mined and mined again whenever it is gone."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SJ_A = ((22, 12), (23, 12), (25, 12), (22, 13), (23, 13), (25, 13), (0, 12), (0, 13))
SJ_B = ((22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (0, 13), (0, 12))
WPS = ((21, 7), (22, 7), (22, 10), (19, 10))
WPS0 = ((21, 4), (21, 7), (22, 7), (22, 10), (19, 10))
WPSW = ((16, 4), (16, 6), (17, 6), (17, 7), (21, 7), (22, 7), (22, 10), (19, 10))   # v100b: from (17,4), west of the core
SEAL = ((22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (21, 14))
LAND = ((18, 10),)
ZONE = ((18, 10), (19, 10), (17, 10), (18, 11), (17, 11), (18, 9))   # v100b: where TF's thrown builders stand r17-26


def senja(post, spawn=((1, (20, 5)),)):
    o = {"post": post}
    if spawn:
        o["spawn"] = spawn
    return {"senja": {"land.mines": (1000, ((18, 3), SJ_A, o), ((18, 21), SJ_B, {"n": 3}))}}


ARMS = {
    # base layout re-written (no post): must play as the base
    "P0": {"senja": {"land.mines": (1000, ((18, 3), SJ_A), ((18, 21), SJ_B, {"n": 3}))}},
    # builder 1 born on (20,5) (10 steps from (19,10)), post r_by 16, hold beside (18,10) to r40, re-lay to r1000
    "P1": senja((WPS, 16, SEAL, LAND, 40, 1000)),
    # as P1 without the spawn tile (V75's (17,4), waypoints round the core): reached (22,10) only r20 in a first try
    "P1n": senja((WPS0, 16, SEAL, LAND, 40, 1000), None),
    # P1 + the landing tile again before the antilau sentinel until r40 (P1 tf68 s1: the r20 builder lived)
    "P2": senja((WPS, 16, SEAL, LAND, 40, 1000, True)),
    # P2 with builder 1 born on (20,4) (P1: builder 2 lost its V75 tile (18,5) and went round by (17,2), r13 to (20,5))
    "P3": senja((WPS, 16, SEAL, LAND, 40, 1000, True), ((1, (20, 4)),)),
    # P2 + builder 2 on its V75 tile (18,5) (P2 / P3: builder 2 took the freed (17,4) and walked round by (17,2))
    "P4": senja((WPS, 16, SEAL, LAND, 40, 1000, True), ((1, (20, 5)), (2, (18, 5)))),
    # v100b: no spawn tile (builder 1 born on its V75 tile (17,4), so builders 0 / 2 / 3 spawn and step as in V75); the
    # walk goes west of the core and along y7 (16 steps: (19,10) r17) instead of V75's way round by (22,2) (r20 (22,10))
    "W1": senja((WPSW, 16, SEAL, LAND, 40, 1000, True), None),
    # W1 with r_by 17 (the seal may be seen first on the r17 step)
    "W2": senja((WPSW, 17, SEAL, LAND, 40, 1000, True), None),
    # W1 with builder 1 born on (16,4) (one step less: (19,10) r16; W1 tf68 s1 arrived r17 and the r17 throw was first)
    "W3": senja((WPSW[1:], 16, SEAL, LAND, 40, 1000, True), ((1, (16, 4)),)),
    # W1 + the landed builder's ways out: with an enemy builder on (18,10) (the r17 throw lands one round before W1's
    # builder can lay), its sentinel tile (18,9) and its other exits (18,11) / (17,10) are mined (landmine._enemy_bot_on)
    "W4": senja((WPSW, 16, SEAL, ((18, 10), (18, 9), (18, 11), (17, 10)), 40, 1000, True), None),
    # v100b T1: no walk, no spawn tile (builder 1 exactly as V75 until the trigger). Trigger by r20 (V75's builder 1 is at
    # (22,8)-(22,10) r18-20): the seal, or an enemy builder on the landing zone. Then mine the thrown builders' ways out:
    # (20,10) (the r17 builder waits on (19,10) and steps there r26, then builds sentinels (24,3) r46 / (19,0) r58 by my
    # core), (18,11) (the r20 builder's step r27 after its (18,9) sentinel), then (18,10) / (17,10) for later throws.
    "T1": senja(((), 20, SEAL + ZONE, ((20, 10), (18, 11), (18, 10), (17, 10)), 40, 1000, True), None),
    # T1 with the builder trigger on the landing zone only (T1 v SENTRY: its walker on the seal tile (23,13) r20 turned
    # T1 on in all 12 games, s12 W->L); the seal tiles still trigger on enemy barriers / turrets
    "T2": senja(((), 20, SEAL, ((20, 10), (18, 11), (18, 10), (17, 10)), 40, 1000, True, ZONE), None),
}


def text(arm):
    s = "\n# v100 arm %s (experiments/2026-12-01-v100-senja-a-tf/mk100.py)\n" % arm
    for m, o in ARMS[arm].items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def main():
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        open(p, "a").write(text(sys.argv[2]))
        print("appended", sys.argv[2], "to", p)
        return
    base, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        d = os.path.join(out, arm)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, ARMS[arm])


main()
