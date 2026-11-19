"""Profile of the ten competition maps that are not sealed (the pool's select and confirm maps): size, symmetry, walls, ore, pit,
economy mode. Used to make the bank (tools/mapgen/gen_bank.py) resemble the pool's kinds. The sealed score maps are never read:
this file does not name that list, and loop/tests/test_bank.py checks that.
Usage:  python3 -I tools/mapgen/pool_profile.py   (writes maps/bank/pool_profile.json)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import mapcodec as mc  # noqa: E402

split = json.load(open(os.path.join(ROOT, "harness", "pool_split.json"), encoding="utf-8"))["split"]
out = {"note": "pool select and confirm maps only; cores are (team, x, y) of the 2x2 block's top-left tile", "maps": {}}
for phase in ("select", "confirm"):
    for name in split[phase]:
        m = mc.read(os.path.join(ROOT, "maps", name + ".map26"))
        p = mc.profile(m)
        p["phase"] = phase
        p["cores"] = m["cores"]
        out["maps"][name] = p
os.makedirs(os.path.join(ROOT, "maps", "bank"), exist_ok=True)
with open(os.path.join(ROOT, "maps", "bank", "pool_profile.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(len(out["maps"]), "maps profiled")
