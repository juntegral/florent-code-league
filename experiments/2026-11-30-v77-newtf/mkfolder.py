"""Copy a bot folder and replace race_sched_data.SCHEDS seats with seats from DATA.py files (make_data outputs) or
opt2.py OUT.json files (best seats).  python3 -I mkfolder.py SRC DST MAP:FILE ..."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v62-race-opt"))
from evalsched import load_scheds, write_data  # noqa: E402
src, dst = sys.argv[1:3]
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
sc = load_scheds(os.path.join(src, "race_sched_data.py"))
for arg in sys.argv[3:]:
    m, f = arg.split(":", 1)
    if f.endswith(".json"):
        for core, v in json.load(open(f)).items():
            s = v["seat"]
            s["ops"] = {int(k): [tuple(x) for x in o] for k, o in s["ops"].items()}
            s["spawns"] = [tuple(x) for x in s["spawns"]]
            sc[m][tuple(int(t) for t in core.split(","))] = s
            print(m, core, "ti", v["ti"], "stock", v["stock"])
    else:
        for core, s in load_scheds(f)[m].items():
            sc[m][core] = s
            print(m, core, "from", os.path.basename(f))
write_data(os.path.join(dst, "race_sched_data.py"), sc, "v77 candidate (experiments/2026-11-30-v77-newtf/mkfolder.py)")
