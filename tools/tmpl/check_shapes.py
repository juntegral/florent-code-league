"""Check bots/v16/tmpl.py shapes against the engine dump (tools/tmpl/engine_shapes.json).
The dump came from tools/tmpl/dump_shapes_bot.py (ct.get_attackable_tiles_from at the centre of maps/dev/dev_big20):
  mkdir B && cp tools/tmpl/dump_shapes_bot.py B/main.py
  DUMP_OUT=tools/tmpl/engine_shapes.json .venv/bin/fcode run B B maps/dev/dev_big20.map26 --seed 1 --tle 10 --json --replay R
  python3 -I tools/tmpl/check_shapes.py      -> prints each shape and OK / DIFF, exit 1 on any DIFF"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../bots/v16"))
import tmpl  # noqa: E402

DIRS = ["NORTH", "NORTHEAST", "EAST", "SOUTHEAST", "SOUTH", "SOUTHWEST", "WEST", "NORTHWEST"]
dump = json.load(open(os.path.join(HERE, "engine_shapes.json")))
bad = 0
for t, ours in (("GUNNER", lambda d: tmpl.RAY[tmpl.K_GUN][d]), ("SENTINEL", lambda d: tmpl.RAY[tmpl.K_SENT][d]),
                ("LAUNCHER", lambda d: tmpl.LAUNCH), ("SPIKE", lambda d: tmpl.SPIKE8)):
    for d, name in enumerate(DIRS):
        a = sorted(map(tuple, dump[t + "." + name]))
        b = sorted(ours(d))
        ok = a == b
        bad += not ok
        print("%-8s %-9s n=%-3d %s" % (t, name, len(a), "OK" if ok else "DIFF engine=%s ours=%s" % (a, b)))
for r2 in sorted(tmpl.VISION):
    print("vision r2 %-2d tiles %d" % (r2, len(tmpl.VISION[r2])))
print("DIFF total", bad)
sys.exit(1 if bad else 0)
