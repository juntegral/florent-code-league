#!/usr/bin/env python3
"""v63 test arms (docs/build-v63-adopt-2026-11-29.md): turns the v62 openings on in an upload-shaped folder made by
experiments/2026-11-29-v37/mkup.py (scratch, never uploaded) by appending per-map overrides to its mapcfg.py.
  python3 -I mkcfg.py FOLDER CAP ADOPT MAP...   (CAP: race.sched_cap; ADOPT: 1 = race.adopt True, 0 = off)"""
import sys

folder, cap, adopt = sys.argv[1], int(sys.argv[2]), sys.argv[3] == "1"
maps = sys.argv[4:]
with open(folder + "/mapcfg.py", "a") as f:
    f.write("\n# v63 test arm (mkcfg.py): openings on\nfor _m in %r:\n    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{"
            "\"race.sched\": _m, \"race.sched_cap\": %d, \"race.adopt\": %r})\n" % (tuple(maps), cap, adopt))
print(folder, cap, adopt, maps)
