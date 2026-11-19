"""M11: split the 29 dev maps into three disjoint sets (select / confirm / score).

Rule (fixed before any bot is measured on them): sort by (area, name) and deal the maps out in
turn, so each set gets the same spread of sizes. Writes map_split.json and a harness config
proposal (harness/florent.json with `maps_by_phase`; the seed ranges are unchanged).
Run: python3 experiments/2026-11-19-env/m11_map_split.py > experiments/2026-11-19-env/m11_map_split.txt
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
man = json.load(open(os.path.join(ROOT, "tools/mapgen/gen_dev_set.manifest.json")))
maps = [{"name": m["name"], "w": m["w"], "h": m["h"], "sym": m["sym"]} for m in man]
maps += [{"name": "dev_open12", "w": 12, "h": 12, "sym": "rot"}, {"name": "dev_walls16", "w": 16, "h": 16, "sym": "rot"},
         {"name": "dev_big20", "w": 20, "h": 20, "sym": "rot"}]  # tools/mapgen/mkpng.py
for m in maps:
    assert os.path.exists(os.path.join(ROOT, "maps/dev", m["name"] + ".map26")), m["name"]
maps.sort(key=lambda m: (m["w"] * m["h"], m["name"]))
phases = ("select", "confirm", "score")
split = {p: [] for p in phases}
for i, m in enumerate(maps):
    split[phases[i % 3]].append(m)
for p in phases:
    areas = [m["w"] * m["h"] for m in split[p]]
    syms = {}
    for m in split[p]:
        syms[m["sym"]] = syms.get(m["sym"], 0) + 1
    print(f"{p}: n={len(split[p])} area min={min(areas)} median={sorted(areas)[len(areas) // 2]} max={max(areas)} symmetry={json.dumps(syms, sort_keys=True)}")
    print("   " + " ".join(m["name"] for m in split[p]))
names = {p: ["dev/" + m["name"] for m in split[p]] for p in phases}
overlap = (set(names["select"]) & set(names["confirm"])) | (set(names["select"]) & set(names["score"])) | (set(names["confirm"]) & set(names["score"]))
print("overlap between sets:", len(overlap))
json.dump(names, open(os.path.join(HERE, "map_split.json"), "w"), indent=1)
base = json.load(open(os.path.join(ROOT, "harness/florent.json")))
base["maps"] = names["select"]
base["maps_by_phase"] = names
json.dump(base, open(os.path.join(HERE, "florent.dev29.proposed.json"), "w"), indent=1)
print("wrote map_split.json and florent.dev29.proposed.json")
