"""v118 arms (docs/build-v118-stale-defend-2026-12-01.md): copies of the base upload folder with MAPCFG lines appended.
  python3 -I experiments/2026-12-01-v118-stale-defend/mk118.py BASE_FOLDER OUT_PARENT ARM
BASE_FOLDER: an mkup.py v75 folder built from bots/v15 with the v116 far_walk line on tjorn B taken out (the base: both
switches off). ARM:
  FW    v116 defense.far_walk ("s", 0, 0) on tjorn B (server v87's line)
  ST    defense.stale True ("kill": the spike's kill time) on tjorn B
  STFW  ST + FW on tjorn B
  STA   defense.stale True on every map (params default)
  SC    defense.stale "core" (the core names the dead tiles) on tjorn B
  SCA   defense.stale "core" on every map (params default: the screen of the other cells)
  SCF   defense.stale "core_far" (dead-only spikes answered inside defend's circle) on tjorn B
  SCFA  defense.stale "core_far" on every map"""
import os
import shutil
import sys

TJB = 'MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{%s})\n'
ARMS = {
    "FW": TJB % '"defense.far_walk": ("s", 0, 0)',
    "ST": TJB % '"defense.stale": True',
    "STFW": TJB % '"defense.far_walk": ("s", 0, 0), "defense.stale": True',
    "SC": TJB % '"defense.stale": "core"',
    "SCF": TJB % '"defense.stale": "core_far"',
}
ALL = {"STA": "True", "SCA": '"core"', "SCFA": '"core_far"'}
HEAD = "\n# v118 arm %s (experiments/2026-12-01-v118-stale-defend/mk118.py)\n"


def main():
    base, outp, arm = sys.argv[1], sys.argv[2], sys.argv[3]
    dst = os.path.join(outp, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    if arm in ALL:
        p = os.path.join(dst, "params.py")
        s = open(p).read()
        old = '_p("defense.stale", False, SWITCH)'
        assert s.count(old) == 1
        open(p, "w").write(s.replace(old, '_p("defense.stale", %s, SWITCH)' % ALL[arm]))
    else:
        open(os.path.join(dst, "mapcfg.py"), "a").write(HEAD % arm + ARMS[arm])
    print(dst)


if __name__ == "__main__":
    main()
