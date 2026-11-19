"""Real-game check of the margin reading (harness core_spec 10): v1 vs starter, 4 dev maps x 1 seed, 4 workers, through the real
command backend with the margin setting of harness/florent.json. Run from the repo root: python3 -I experiments/2026-11-19-margin-real/run.py"""
import json, os, sys
sys.path.insert(0, os.getcwd())
from harness.core import race
from harness.core.backends.command import CommandBackend
c = json.load(open("harness/florent.json"))
maps = ["dev/gen_rot_8x8", "dev/gen_mx_12x12", "dev/dev_walls16", "dev/gen_my_24x14"]
conf = dict(c, maps=maps, maps_by_phase={"score": maps}, seed_ranges={"select": [10**6, 10**6], "confirm": [10**6 + 1, 10**6 + 1], "score": [4000, 4000]})
be = CommandBackend(conf)
res, rows = race.score(be, "bots/v1", "bots/starter", "tle10", 4, set(), True, 4)
for r in rows:
    print(r["unit"], "d=%+.2f" % r["d"], "m=%s" % r["m"])
print(json.dumps({k: v for k, v in res.items() if k.startswith(("mean", "se", "m_", "verdict", "valid", "clusters"))}))
