"""The v77 MAPCFG variants tried (docs/build-v77-new-tf-2026-11-30.md): each is a copy of SRC with lines appended to
its mapcfg.py (variant.py).  python3 -I mkvars.py SRC UPDIR NAME ..."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HB = ('_m = MAPCFG["hallands"]["land.mines"]',
      'MAPCFG["hallands"] = dict(MAPCFG["hallands"], **{"land.mines": (_m[0], _m[1], ((28, 28), %s, {"n": 1, "from": %d}))})')
HA = 'MAPCFG["heimaey"] = dict(MAPCFG.get("heimaey", {}), **{"land.mines": (1000, ((3, 5), %s, {"n": %d}))})'
HA_T = "((10, 4), (9, 4), (10, 3), (8, 4), (8, 6), (8, 7))"
V = {
    # heimaey seat A: TF builders 2 / 4 walk (10,3)-(10,4)-(9,4)-(8,4) r26-31 to the r47 sentinel (8,6)
    "hA0": [HA % (HA_T, 0)], "hA1": [HA % (HA_T, 1)], "hA2": [HA % (HA_T, 2)], "hA3": [HA % (HA_T, 3)],
    # hallands seat B: TF builder 2 comes down x=26 (r27-39), stands (25,19) r44-68, (26,20)-(26,24) r69-73
    "hB1": [HB[0], HB[1] % ("((26, 21), (25, 20), (26, 22), (20, 24), (26, 18), (26, 17), (24, 16), (20, 25))", 46)],
    "hB2": [HB[0], HB[1] % ("((26, 21), (25, 20), (26, 22), (20, 24), (26, 18), (26, 17), (24, 16), (20, 25))", 30)],
    "hB3": [HB[0], HB[1] % ("((26, 22), (26, 21), (26, 23), (25, 20), (20, 24), (26, 17), (24, 16), (20, 25))", 46)],
    # gotland: TF's new order as the race order of both seats (SRC = mkfolder.py copy with gotland:<tf data> seats)
    "gT": ['MAPCFG["gotland"] = {"race.sched": "gotland", "race.sched_fallback": "enemy", "race.die_now": True}'],
    "gT2": ['MAPCFG["gotland"] = {"race.sched": "gotland", "race.sched_fallback": "enemy", "race.sched_hold": 1000, '
            '"race.die_now": True}'],
}
src, up = sys.argv[1:3]
for n in sys.argv[3:]:
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "variant.py"), src, up, n] + V[n], check=True)
