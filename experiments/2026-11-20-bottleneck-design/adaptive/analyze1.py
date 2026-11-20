#!/usr/bin/env python3
"""Tables from observe.jsonl + damage.jsonl (combat games only). Usage: python3 -I analyze1.py"""
import json, os, statistics as S
H = os.path.dirname(os.path.abspath(__file__))
ob = {(r["match_id"], r["game"]): r for r in map(json.loads, open(os.path.join(H, "observe.jsonl")))}
dm = {(r["match_id"], r["game"]): r for r in map(json.loads, open(os.path.join(H, "damage.jsonl")))}
war = [k for k, r in ob.items() if r.get("mode") != "eco"]
opps = sorted(set(ob[k]["opponent"] for k in war))
def q(x):
    x = sorted(v for v in x if v is not None)
    return "%4d/%5g/%4d n%2d" % (x[0], S.median(x), x[-1], len(x)) if x else "   -/    -/   - n 0"
print("combat games", len(war), "won", sum(ob[k]["won"] for k in war), "GO", sum(ob[k]["go"] is not None for k in war),
      "PLACE", sum(ob[k]["place"] is not None for k in war), "damage rows unmatched", sum(dm[k]["dmg_unmatched"] for k in war))
print("\n[T1] damage to us by cause, rounds <= 100: games with any / median points among those games")
for o in opps:
    g = [k for k in war if ob[k]["opponent"] == o]
    print("  %-22s games %d won %d GO %d PLACE %d" % (o, len(g), sum(ob[k]["won"] for k in g), sum(ob[k]["go"] is not None for k in g), sum(ob[k]["place"] is not None for k in g)))
    for cause in ("builder", "spike", "gunner", "sentinel"):
        s = "     %-8s" % cause
        for tgt in ("bld", "bot", "core"):
            v = [dm[k]["dmg"].get(cause, {}).get(tgt, {}).get("100", 0) for k in g]
            nz = [x for x in v if x]
            s += " | %s: %2d games, med %4g" % (tgt, len(nz), S.median(nz) if nz else 0)
        l = [dm[k]["lost"].get(cause, {}).get("100", 0) for k in g]
        s += " | our buildings lost: %2d games, med %g, sum %d" % (sum(1 for x in l if x), S.median([x for x in l if x]) if any(l) else 0, sum(l))
        print(s)
    el = [dm[k]["entr_lost"]["100"] for k in g]
    print("     entrance-tile buildings lost by r100: %d games, sum %d" % (sum(1 for x in el if x), sum(el)))
print("\n[T2] our voltium: round of first / >=60 / >=140 collected (min/med/max n) and games never reaching 60")
for o in opps:
    g = [k for k in war if ob[k]["opponent"] == o]
    print("  %-22s first %s | v60 %s | v140 %s | never60 %2d | GO %s" % (o, q([dm[k]["volt"]["first"] for k in g]), q([dm[k]["volt"]["v60"] for k in g]),
          q([dm[k]["volt"]["v140"] for k in g]), sum(dm[k]["volt"]["v60"] is None for k in g), q([ob[k]["go"] for k in g])))
print("\n[T2b] by map: never reached voltium 60 / games, per opponent")
maps = sorted(set(ob[k]["map"] for k in war))
print("  %-22s" % "" + "".join("%10s" % m for m in maps))
for o in opps:
    s = "  %-22s" % o
    for m in maps:
        g = [k for k in war if ob[k]["opponent"] == o and ob[k]["map"] == m]
        s += "%10s" % ("%d/%d" % (sum(dm[k]["volt"]["v60"] is None for k in g), len(g)))
    print(s)
print("  won / games")
for o in opps:
    s = "  %-22s" % o
    for m in maps:
        g = [k for k in war if ob[k]["opponent"] == o and ob[k]["map"] == m]
        s += "%10s" % ("%d/%d" % (sum(ob[k]["won"] for k in g), len(g)))
    print(s)
