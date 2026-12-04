"""Group losses by cause (rule below) with count and Ti lost (their final titanium_collected - ours).
  python3 -I groups.py loss.jsonl
Rule: core_destroyed -> 'sentinel core kill' (split by our linked harvesters at the last checkpoint <= 1);
tiebreak with our linked harvesters <= 1 at r200 or r400 -> 'spike strangle (lines dead) -> tiebreak';
other tiebreak -> 'out-collected with lines alive'."""
import json
import sys

groups = {}
for line in open(sys.argv[1]):
    g = json.loads(line)
    if g["win"]:
        continue
    e = g["eco"]
    links = [e[r].get("us_link") for r in ("200", "400") if r in e]
    last = e[max(e, key=int)].get("us_link")
    if g["wc"] == "core_destroyed":
        k = "sentinel core kill, our lines already dead" if last is not None and last <= 1 else "sentinel core kill, lines alive"
    elif any(x is not None and x <= 1 for x in links):
        k = "spike strangle (lines dead) -> tiebreak"
    else:
        k = "out-collected with lines alive"
    groups.setdefault(k, []).append((g["game"], g["final_tc"][1] - g["final_tc"][0], g["final_tc"]))
for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    print("%-45s n %2d  Ti lost %6d  | %s" % (k, len(v), sum(x[1] for x in v), ", ".join("%s %d" % (a, b) for a, b, _ in v)))
