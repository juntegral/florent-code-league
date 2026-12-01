"""v89 arms (dovre): a copy of an upload folder (BASE) with MAPCFG["dovre"] overrides appended to its mapcfg.py.
  python3 -I mk89.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk89.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
Seat B's core is (27,27), seat A's (2,2) (mapid_data key (31,31,x,y))."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
B = (27, 27)
# the two tiles where TF (9 of 9 server losses, r48 / r51) and Merch (8 of 8, r81 / r93) stand their first spikes on our
# half; (26,25) also Clankers 3 and Coreflood 4 games. Our own lines used neither in 36 server games (spk89.py).
T2 = ((26, 25), (24, 29))
ARMS = {
    "K2": {"land.mines": (1000, (B, T2, {"n": 1, "from": 10}))},
    "K1": {"land.mines": (1000, (B, ((24, 29),), {"n": 1, "from": 10}))},
    "K2n2": {"land.mines": (1000, (B, T2, {"n": 2, "from": 10}))},
    "K3": {"land.mines": (1000, (B, T2 + ((26, 19),), {"n": 1, "from": 10}))},
    "G": {"lam.gate": ("pulse", "raid")},
    "K2G": {"land.mines": (1000, (B, T2, {"n": 1, "from": 10})), "lam.gate": ("pulse", "raid")},
    "N5": {"bots.n_open": 5},
    "S3": {"lam.starve": (3, (B,))},
    "K2S3": {"land.mines": (1000, (B, T2, {"n": 1, "from": 10})), "lam.starve": (3, (B,))},
}


def text(arm):
    return "\n# v89 arm %s (experiments/2026-12-01-v89-dovre/mk89.py)\nMAPCFG[\"dovre\"] = dict(MAPCFG.get(\"dovre\", {}), **%r)\n" % (
        arm, ARMS[arm])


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
