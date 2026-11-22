"""Round-by-round events of one game in a round window (decoded game from verify_maps.py): place / remove / attack /
heal / fire / damage / mine, with team and tile; and the per-round team numbers (ti, ti_collected, ammo, voltium).
Usage: python3 -I window.py DECODED_DIR GAME R0 R1 [KINDS]   (KINDS: comma list of event kinds, default all but stdout)"""
import json
import os
import sys
d, n, r0, r1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
kinds = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None
g = json.load(open(os.path.join(d, "game_%d.json" % n)))
print("# game %d rounds %d-%d kinds %s" % (n, r0, r1, sorted(kinds) if kinds else "all"))
ev = {}
for e in g["events"]:
    if r0 <= e[0] <= r1 and e[1] not in ("stdout", "stdout_error") and (kinds is None or e[1] in kinds):
        ev.setdefault(e[0], []).append(e)
for r in range(r0, r1 + 1):
    a, b = g["rounds"][r]["A"], g["rounds"][r]["B"]
    print("r%d A ti %d col %d volt %d ammo %d | B ti %d col %d volt %d ammo %d" % (
        r, a["titanium"], a["titanium_collected"], a["voltium"], a["ammo"], b["titanium"], b["titanium_collected"], b["voltium"], b["ammo"]))
    for e in ev.get(r, []):
        print("   ", e[1:])
