"""v133: test the user's rule on decoded opponent denial (deny_decode.py output), per opponent.

Usage: python3 -I deny_rule.py DENY.jsonl
Rule under test (docs/RULINGS.md 2026-12-02 00:2x): on our-side ore the opponent reached first, spikes go on the
side toward OUR core and barriers on the ore toward THEIR core.
Measures (deduped identical games), only items on/next to our-side ore (walking distance, Euclidean on pit maps):
  A. barrier placement: on the ore tile vs next to it; spike placement: on vs next to.
  B. for spikes next to an ore: is the spike tile closer to our core than the ore it touches (approach side)?
  C. in the same ore cluster, spike and barrier within 30 rounds: which is closer to our core.
  D. timing: built before our first builder came on/next to that ore; builder thrown before; lifetime;
     destroyed next round by its owner (no damage); our harvester on that ore later.
"""
import json
import sys
from collections import Counter, defaultdict


def dist(it, tile):
    if tile:
        a, b = it["du_t"], it["dt_t"]
        if a is None or b is None:
            a, b = it["eu_t"], it["et_t"]
    else:
        a, b = it["du"], it["dt"]
        if a is None or b is None:
            a, b = it["eu"], it["et"]
    return a, b


def main():
    games = []
    seen = set()
    for line in open(sys.argv[1]):
        g = json.loads(line)
        sig = (g["opp"], g["map"], g["seat"], tuple((i["r"], i["kind"], i["x"], i["y"]) for i in g["items"]))
        if sig in seen:
            continue
        seen.add(sig)
        games.append(g)
    by = defaultdict(list)
    for g in games:
        by[g["opp"]].append(g)
    for opp, gs in sorted(by.items()):
        c = Counter()
        lifes = defaultdict(list)
        for g in gs:
            items = []
            for it in g["items"]:
                if it["kind"] == "mine":
                    continue
                a, b = dist(it, False)
                if not a < b:
                    continue
                items.append(it)
                k = it["kind"]
                c[k] += 1
                c[k + ("_on" if it["on_ore"] else "_adj")] += 1
                if not it["on_ore"] and k == "spike":
                    ta, _ = dist(it, True)
                    c["spike_adj_tile_" + ("nearer_us" if ta < a else ("same" if ta == a else "farther"))] += 1
                if it["our_first_near"] is None or it["our_first_near"] > it["r"]:
                    c[k + "_before_us"] += 1
                if it["r"] < 60:
                    c[k + "_r<60"] += 1
                if it["b_thrown"] is not None:
                    c[k + "_thrown_builder"] += 1
                if it["died"] is not None and it["died"] - it["r"] <= 1 and it["hp_min"] == it["max_hp"]:
                    c[k + "_selfdestroy_next_round"] += 1
                if it["our_harv"] is not None and it["our_harv"] > it["r"]:
                    c[k + "_we_harvest_later"] += 1
                lifes[k].append((it["died"] if it["died"] is not None else 1000) - it["r"])
            byc = defaultdict(list)
            for it in items:
                byc[it["cluster"]].append(it)
            for xs in byc.values():
                for s in (i for i in xs if i["kind"] == "spike"):
                    bb = [b for b in xs if b["kind"] == "barrier" and abs(b["r"] - s["r"]) <= 30]
                    if not bb:
                        continue
                    ds = dist(s, True)[0]
                    db = sum(dist(b, True)[0] for b in bb) / len(bb)
                    c["pkg"] += 1
                    c["pkg_spike_nearer_us" if ds < db else ("pkg_barrier_nearer_us" if db < ds else "pkg_level")] += 1
                    print("  pkg", opp, g["map"], g["seat"], g["gid"][:8], "spike r%d (%d,%d) d%s" % (s["r"], s["x"], s["y"], ds),
                          "barriers", [(b["r"], b["x"], b["y"], dist(b, True)[0]) for b in bb])
        print("==", opp, "distinct games", len(gs), "with any our-side deny", sum(
            1 for g in gs if any(dist(i, False)[0] < dist(i, False)[1] and i["kind"] != "mine" for i in g["items"])))
        for k in sorted(c):
            print("   %-40s %d" % (k, c[k]))
        for k, v in lifes.items():
            v.sort()
            print("   lifetime %-8s p25/50/75 %d/%d/%d" % (k, v[len(v) // 4], v[len(v) // 2], v[3 * len(v) // 4]))


if __name__ == "__main__":
    main()
