#!/usr/bin/env python3
"""Which puppets carry the posted builder (docs/build-v130-side-spike-2026-12-02.md 3.1): per puppet script (every
experiments/*/puppets/*.json.gz, or the slugs given), the scripted heal steps on a scripted spike tile within Chebyshev 8
of our core block, and the first such round.  python3 -I pupheal.py [SLUG ...]"""
import glob
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


want = set(sys.argv[1:])
seen = set()
for p in sorted(glob.glob(os.path.join(ROOT, "experiments", "*", "puppets", "*.json.gz")), reverse=True):
    slug = os.path.basename(p)[:-8]
    if (want and slug not in want) or slug in seen:
        continue
    seen.add(slug)
    sc = json.loads(gzip.open(p).read())
    own = tuple(sc["own"])
    spk = set()
    for b in sc["bots"]:
        for st in b.get("steps", []):
            if st[1] == "build" and st[2] == "spike":
                spk.add((st[3], st[4]))
    n = 0
    first = None
    for b in sc["bots"]:
        for st in b.get("steps", []):
            if st[1] == "heal" and (st[2], st[3]) in spk and cheb_block(st[2], st[3], own) <= 8:
                n += 1
                first = st[0] if first is None else min(first, st[0])
    print("%-28s %-10s %s heals_on_spikes_near_us=%3d first=%s server=%s" % (
        slug, sc.get("map"), sc.get("seat"), n, first, (sc.get("server") or {}).get("winner")))
