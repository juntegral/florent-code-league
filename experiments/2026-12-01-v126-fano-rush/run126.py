#!/usr/bin/env python3
"""Paired local games for v126: experiments/2026-12-01-v122-sognefjord-tf/run122.py with this folder's puppets first
(then v123's and the older fano puppet folders).
  python3 -I run126.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run122)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf"))
import run122  # noqa: E402

for _d in ("experiments/2026-12-01-v93-fano/puppets", "experiments/2026-12-01-v108-samso-fano-a-tf/puppets",
           "experiments/2026-12-01-v123-tjorn-fable/puppets", "experiments/2026-12-01-v126-fano-rush/puppets"):
    run122.R.PUPS.insert(0, _d)

# v126: puppets walk over their own mines (pup_main126.py = v122's with the fix, pup_main126g.py = the gauntlet's with
# the fix); built under SCRATCH/pup126 so the older puppet folders under SCRATCH/pup are not reused.
_R = run122.R


def _build(sc, basedir, dst):
    import json
    import shutil
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(HERE, "pup_main126.py" if "lsd" in sc else "pup_main126g.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = _R.board(_R.mapcodec.read(os.path.join(_R.MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "lsd") if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


def _pd(S, slug):
    import gzip
    import json
    dst = os.path.join(S, "pup126", slug)
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        for d in _R.PUPS:
            p = os.path.join(ROOT, d, slug + ".json.gz")
            if os.path.exists(p):
                _build(json.loads(gzip.open(p).read()), os.path.join(S, "up", "v75"), dst)
                break
    return dst


_R.pup_dir = _pd

if __name__ == "__main__":
    run122.main()
