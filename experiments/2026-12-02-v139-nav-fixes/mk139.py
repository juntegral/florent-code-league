#!/usr/bin/env python3
"""v139 arms: copy BASE (an upload-shaped folder of bots/v15, e.g. SCRATCH/up/v75) to OUTDIR/<ARM> and lay the arm's
settings on every map (main.py: make_map_player(..., (V75, MARK, ARM_SET), MAPCFG)); arms joined with "+".
  python3 -I mk139.py BASE OUTDIR ARM [ARM...]"""
import hashlib
import os
import shutil
import sys

ARMS = {
    "KT": {"nav.known_terrain": True},
    "BW": {"nav.bump_wait": 2},
    "BW1": {"nav.bump_wait": 1},
    "KR": {"nav.known_terrain": "raid"},
}


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


base, out = sys.argv[1], sys.argv[2]
for arm in sys.argv[3:]:
    st = {}
    for part in arm.split("+"):
        st.update(ARMS[part])
    dst = os.path.join(out, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst, ignore=shutil.ignore_patterns("__pycache__"))
    p = os.path.join(dst, "main.py")
    s = open(p).read()
    old = "(V75, MARK)"
    assert s.count(old) == 1, p
    s = s.replace(old, "(V75, MARK, %r)" % st)
    open(p, "w").write(s)
    print(arm, dst, h(dst))
