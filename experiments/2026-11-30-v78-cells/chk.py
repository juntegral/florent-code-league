"""Check that a bot folder's MAPCFG[MAP] passes params.as_cfg (a bad set silently plays the base) and print its race seats.
  python3 -I experiments/2026-11-30-v78-cells/chk.py FOLDER MAP ..."""
import os, sys
d = os.path.abspath(sys.argv[1])
sys.path.insert(0, d)
import params, mapcfg, race_sched  # noqa: E402
for m in sys.argv[2:]:
    try:
        c = params.as_cfg(mapcfg.MAPCFG[m])
        print(m, "ok", {k: v for k, v in c["race"].items() if v}, "land.mines seats:",
              [s[0] for s in c["land"]["mines"][1:]] if c["land"]["mines"] else None)
    except Exception as e:
        print(m, "BAD", repr(e))
    for core, s in race_sched.SCHEDS.get(m, {}).items():
        print("  ", core, s.get("src"), "ops", sum(len(o) for o in s["ops"].values()))
