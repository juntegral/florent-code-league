#!/usr/bin/env python3
"""v64 test arms (docs/build-v64-close-maps-2026-11-29.md): appends per-map choke.mines overrides to the mapcfg.py of an
upload-shaped folder (experiments/2026-11-29-v37/mkup.py; scratch, never uploaded).
  python3 -I mkcfg.py FOLDER N R_END MAP...      (N: choke.n, the builder number; R_END: choke.mines round limit)

TILES: per map and per our core (top-left), TF's sentinel tile that hits that core (a mine there: no enemy building on it,
R-MIN-07) and that tile's orthogonal non-wall neighbours (the only tiles a builder can build it from; a mine there kills
the builder, R-MIN-06), nearest first. Sentinel tiles from TF core-kill wins (mkproxy.py SPOTS)."""
import sys

TILES = {
    "tjorn": (((3, 13), ((7, 10), (8, 10))), ((17, 13), ((14, 10), (13, 10)))),
    "fano": (((3, 3), ((9, 4), (8, 4), (9, 3), (10, 4))), ((11, 11), ((8, 9), (9, 9), (8, 10), (7, 9), (8, 8)))),
    "heimaey": (((3, 5), ((9, 5), (8, 5), (9, 4), (9, 6), (10, 5))), ((21, 13), ((21, 19), (21, 18), (20, 19), (22, 19)))),
    "senja": (((18, 3), ((18, 9), (18, 10), (17, 9), (19, 9))), ((18, 21), ((22, 25), (22, 24), (21, 25), (23, 25)))),
    "samso": (((3, 5), ((8, 1), (8, 2), (7, 1), (9, 1), (8, 0))), ((21, 19), ((17, 16), (17, 17), (17, 15), (18, 16)))),
}

if __name__ == "__main__":
    folder, n, r_end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    maps = sys.argv[4:]
    with open(folder + "/mapcfg.py", "a") as f:
        f.write("\n# v64 test arm (mkcfg.py): mines on TF's sentinel tile and its stands\n")
        for m in maps:
            f.write("MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **{\"choke.mines\": %r, \"choke.n\": %d})\n"
                    % (m, m, (r_end,) + TILES[m], n))
    print(folder, n, r_end, maps)
