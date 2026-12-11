#!/usr/bin/env python3
"""Fresh generated maps for one verdict: the recipes and drawing of tools/mapgen/gen_bank.py's extension (ext_recipes,
make), with a new seed, written to OUTDIR (scratch). Checks of gen_bank.make apply (ore and enemy core reachable).

  python3 -I experiments/2026-12-11-exp-a/gen_maps.py SEED N OUTDIR      -> OUTDIR/g<SEED>_<k>_<sym>_<w>x<h>[_isl].map26
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import gen_bank as gb  # noqa: E402
import mapcodec as mc  # noqa: E402


def main():
    seed, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    os.makedirs(out, exist_ok=True)
    rng = random.Random(seed)
    recs = gb.ext_recipes(rng, max(n, gb.N_XL_WHOLE + gb.N_XL_ECO + gb.N_PIT_ECO + gb.N_PIT_STD + 1))[:n]
    for k, r in enumerate(recs):
        m = None
        for wall in (r["wall"], "dense", "medium"):
            r["wall"] = wall
            for _ in range(500):
                m = gb.make(rng, r)
                if m:
                    break
            if m:
                break
        if not m:
            continue
        w, h = r["size"]
        name = "g%d_%03d_%s_%dx%d%s" % (seed, k, r["sym"], w, h, "_isl" if r["pit"] else "")
        with open(os.path.join(out, name + ".map26"), "wb") as f:
            f.write(mc.encode(m))
    print(len(os.listdir(out)), "maps in", out)


if __name__ == "__main__":
    main()
