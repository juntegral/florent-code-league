"""v96 fano arms (docs/build-v96-fano-2-2026-12-01.md): a copy of an upload folder (BASE, mkup.py of bots/v15) with
MAPCFG overrides appended to its mapcfg.py (the method of experiments/2026-12-01-v93-fano/mk93.py).
  python3 -I mk96.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk96.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
fano: seat A core (3,3), seat B core (11,11) (2x2). Seat B land.mines = v70 TF list (builder 0), seat A = v86 (n 3, trig).
Gate numbers (v96 near2.py over the v93 replays, min r2 of an enemy builder to a tile of my core by r15):
  seat A: pan67 8, clk69 1 | RUSHT 34, CUTT 34, mirror 34.   seat B: clk69 10 | CUTT 25, RUSHT 32, mirror 50.
  -> gate (15, 18)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
A_TF = ((9, 4), (8, 4), (9, 3), (10, 4))          # v64 choke.mines seat A
B_CLK = ((10, 7), (9, 7))                         # Clankers' first builder, seat B, r12-16 (v93)
B_LAND = ((8, 8), (11, 4), (12, 5), (13, 10), (14, 8), (8, 12), (11, 14), (14, 14))     # v70 TF list
A_LAND = ((4, 11), (5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1))   # v86
A_LAND_OPT = {"n": 3, "trig": (20, 36)}
GATE = (15, 18)
A_RING_G = ((5, 5, "S"), (2, 5, "S"), (5, 2, "S"), (2, 2, "S"))          # gated corner ring (we eat rocks)
B_RING_G = ((10, 10, "S"), (13, 10, "S"), (10, 13, "S"), (13, 13, "S"))
B_CLK_G = ((10, 7, "M"), (9, 7, "M"))


def land(b_opt=None):
    b = ((11, 11), B_LAND, b_opt) if b_opt else ((11, 11), B_LAND)
    return (400, b, ((3, 3), A_LAND, A_LAND_OPT))


ARMS = {
    # v93 MB with seat B's choke builder 1 (builder 0 keeps the land list)
    "MB1": {"fano": {"choke.mines": (200, ((3, 3), A_TF), ((11, 11), B_CLK, {"n": 1})), "choke.n": 0}},
    # v93 MB with the listed order
    "MBO": {"fano": {"choke.mines": (200, ((3, 3), A_TF), ((11, 11), B_CLK)), "choke.n": 0, "choke.order": True}},
    # seat B land list: each tile once; laid again only after an enemy sentinel is known
    "NS": {"fano": {"land.mines": land({"relay": "sent"})}},
    # gated corner ring, both seats (listed order: ring first once the gate is on)
    "RG": {"fano": {"choke.mines": (200, ((3, 3), A_RING_G + A_TF, {"gate": GATE}), ((11, 11), B_RING_G, {"gate": GATE})),
                    "choke.n": 0, "choke.order": True}},
    # gated ring seat A only
    "RGA": {"fano": {"choke.mines": (200, ((3, 3), A_RING_G + A_TF, {"gate": GATE})), "choke.n": 0, "choke.order": True}},
    # gated ring + gated path mines seat B by builder 1
    "RGB1": {"fano": {"choke.mines": (200, ((3, 3), A_RING_G + A_TF, {"gate": GATE}),
                                      ((11, 11), B_RING_G + B_CLK_G, {"gate": GATE, "n": 1})),
                      "choke.n": 0, "choke.order": True}},
    # RGB1 with "nosent" in both seats' gates (tf68 A: the ring at r19 after TF's sentinel (7,6) r9 lost 2 of 4 wins)
    "RGS": {"fano": {"choke.mines": (200, ((3, 3), A_RING_G + A_TF, {"gate": GATE, "nosent": True}),
                                     ((11, 11), B_RING_G + B_CLK_G, {"gate": GATE, "n": 1, "nosent": True})),
                     "choke.n": 0, "choke.order": True}},
    # RGS with seat A's v64 TF tiles laid only after an enemy sentinel is known (server 93673d06 g7: those mines closed
    # x=9 at y=3-4, the way east to the Ti ore (11,5); Clankers took it)
    "RGT": {"fano": {"choke.mines": (200, ((3, 3), A_RING_G + tuple(t + ("T",) for t in A_TF), {"gate": GATE, "nosent": True}),
                                     ((11, 11), B_RING_G + B_CLK_G, {"gate": GATE, "n": 1, "nosent": True})),
                     "choke.n": 0, "choke.order": True}},
}


def text(arm):
    s = "\n# v96 arm %s (experiments/2026-12-01-v96-fano2/mk96.py)\n" % arm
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
        if "+" in arm:          # a combination: later arms' keys win
            parts = arm.split("+")
            ARMS[arm] = {"fano": {}}
            for p in parts:
                ARMS[arm]["fano"].update(ARMS[p]["fano"])
        d = os.path.join(out, arm)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, ARMS[arm])


main()
