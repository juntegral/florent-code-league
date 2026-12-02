#!/usr/bin/env python3
"""v141 arms (docs/build-v141-raider-side-2026-12-02.md): copy BASE (an upload-shaped folder of this branch's bots/v15,
every option off, e.g. SCRATCH/up/new_off) to OUTDIR/<ARM> and append the arm's MAPCFG lines to its mapcfg.py.
  python3 -I mk141.py BASE OUTDIR ARM [ARM...]"""
import hashlib
import os
import shutil
import sys

OPT = ['def _opt141(tr, core, **kw):',
       '    return tr[:3] + tuple(tuple(e[:4]) + (dict(e[4] if len(e) > 4 else {}, **kw),) if tuple(e[0]) == core else e',
       '                          for e in tr[3:])']


def seat(key, m, core, kw):
    """The option on one seat only (a seat key over the map's throw.raid; the other seat keeps the map's entry)."""
    return ['MAPCFG["%s"] = dict(MAPCFG.get("%s", {}), **{"throw.raid": _opt141(MAPCFG["%s"]["throw.raid"], %s, %s)})'
            % (key, key, m, core, kw)]


def side(v, cells=("sA", "sB", "hB")):
    out = list(OPT)
    if "sA" in cells:
        out += seat("sognefjord@2,11", "sognefjord", "(2, 11)", "side=%s" % v)
    if "sB" in cells:
        out += seat("sognefjord@32,11", "sognefjord", "(32, 11)", "side=%s" % v)
    if "hB" in cells:
        out += seat("hallands@28,28", "hallands", "(28, 28)", "side=%s" % v)
    return out


def commit(cells=("sA", "sB")):
    out = list(OPT)
    if "sA" in cells:
        out += seat("sognefjord@2,11", "sognefjord", "(2, 11)", "commit=True")
    if "sB" in cells:
        out += seat("sognefjord@32,11", "sognefjord", "(32, 11)", "commit=True")
    return out


ARMS = {
    # S0: side (keep 10, wait 12, tend 0) on the three live raider seats: build T, then go on at once
    "S0": side("(10, 12, 0)"),
    # S16: the same, then heal T from the stand while their builder still mends S, at most 16 rounds (4 strikes on B)
    "S16": side("(10, 12, 16)"),
    # CM: v122 commit on both sognefjord seats (re-evaluation under the 2026-12-02 rule)
    "CM": commit(),
}


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


if __name__ == "__main__":
    base, out = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        dst = os.path.join(out, a)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst, ignore=shutil.ignore_patterns("__pycache__"))
        with open(os.path.join(dst, "mapcfg.py"), "a") as f:
            f.write("\n# v141 arm %s (experiments/2026-12-02-v141-raider-side/mk141.py)\n" % a + "\n".join(ARMS[a]) + "\n")
        print(a, dst, h(dst))
