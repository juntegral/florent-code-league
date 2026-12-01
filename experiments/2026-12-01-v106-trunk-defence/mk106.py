"""v106 arms: a copy of an upload folder (BASE) with MAPCFG overrides appended to its mapcfg.py (mk103.py's method).
  python3 -I mk106.py BASEDIR OUTROOT NAME ARM ...      (OUTROOT/NAME is (re)made; the arms' overrides laid in order)
  python3 -I mk106.py --write ARM ...                   (append the arms' overrides to bots/v15/mapcfg.py)
An arm is (maps, overrides): each map's entry gets the overrides (dict(MAPCFG.get(map, {}), **overrides)); seat keys
("<map>@x,y", v103) are laid after the map's entry, so a seat key of the same name still wins there.
Arms (docs/build-v106-trunk-defence-2026-12-01.md; trunk design docs/trunk-line-design-2026-12-01.md 4.4, 5):
  N1   unspike.trunk 4: the enemy spike on / beside a cut trunk tile first, then re-lay (unspike.py)
  S1   chain.shield (3, 8, 2, 60)        S2   chain.shield (4, 8, 3, 60)
  S3   S2 + econ.line_cap 3.0            S4   S2 + unspike.radius 8
Maps: the five open / throw maps of the trunk study (sognefjord, hallands, heimaey, fano, gotland). Per-map forms are
named <ARM>_<map> (e.g. N1_fano)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAPS = ("sognefjord", "hallands", "heimaey", "fano", "gotland")
S2 = {"chain.shield": (4, 8, 3, 60)}
BASE = {
    "N1": {"unspike.trunk": 4},
    "S1": {"chain.shield": (3, 8, 2, 60)},
    "S2": S2,
    "S3": dict(S2, **{"econ.line_cap": 3.0}),
    "S4": dict(S2, **{"unspike.radius": 8}),
}
ARMS = {}
for k, d in BASE.items():
    ARMS[k] = (MAPS, d)
    for m in MAPS:
        ARMS["%s_%s" % (k, m)] = ((m,), d)


def lines(arm):
    ms, d = ARMS[arm]
    out = "\n# v106 arm %s (experiments/2026-12-01-v106-trunk-defence/mk106.py)\n" % arm
    for m in ms:
        out += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, d)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        for arm in sys.argv[2:]:
            s = open(p).read()
            assert "v106 arm %s " % arm not in s
            open(p, "a").write(lines(arm))
            print("wrote", arm, ARMS[arm])
    else:
        base, out, name = sys.argv[1], sys.argv[2], sys.argv[3]
        dst = os.path.join(out, name)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        for arm in sys.argv[4:]:
            open(os.path.join(dst, "mapcfg.py"), "a").write(lines(arm))
        print(name, [ARMS[a] for a in sys.argv[4:]])
