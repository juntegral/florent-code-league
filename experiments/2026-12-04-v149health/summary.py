"""One line per loss and aggregates for enemy spikes near our core (Chebyshev <= 4).  python3 -I summary.py loss.jsonl"""
import json
import sys
from collections import Counter


def q(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    return "n%d min %d med %d max %d" % (len(xs), xs[0], xs[len(xs) // 2], xs[-1])


near_all = []
for line in open(sys.argv[1]):
    g = json.loads(line)
    if g["win"]:
        continue
    e = g["eco"]
    sp = g["enemy_spikes_our_half"]
    near = [s for s in sp if s["d_core"] <= 4]
    for s in near:
        s["game"] = g["game"]
    near_all += near
    hvk = sum(s["kills_kind"].get("harvester", 0) for s in sp)
    def ec(r):
        v = e.get(r)
        return "r%s %5d/%5d L%s/%s" % (r, v["us_tc"], v["them_tc"], v.get("us_link"), v.get("them_link")) if v else "r%s -" % r
    print("%-20s %-26s %s %s %s fin %5d/%5d | espk %2d near%2d inlet%2d kills %3d hv %2d first %s "
          "| ours spk %2d mine %2d(trig %d) bar %2d heal %3d att %d | 1st hv lost %s | 1st core dmg %s %s | idle60 %d/%d inletbld %d" % (
              g["game"], g["end"], ec("100"), ec("200"), ec("400"),
              g["final_tc"][0], g["final_tc"][1], len(sp), len(near), sum(1 for s in sp if s["beside_inlet"]),
              sum(s["kills"] for s in sp), hvk, g["first_espike"], g["our_spikes"]["n"], g["our_mines"]["n"],
              g["our_mines"]["triggered"], g["our_barriers"], g["our_heals"], g["our_attacks_on_espikes"],
              g["first_hv_killed"][0] if g["first_hv_killed"] else None, g["first_core_dmg"], g["core_hits"], len(g["idle_builders_60"]),
              g["builders_total"], len(g["own_noncv_on_inlet"])))

print("\n== enemy spikes on our half within Chebyshev 4 of our core:", len(near_all), "in", len({s["game"] for s in near_all}), "games")
wb = [s for s in near_all if "stand" in s]
print("with builder found", len(wb))
print("stood on stand tile before building:", Counter(s.get("stood_rounds") for s in wb))
print("warning (rounds on our half before build):", q(s.get("warning_rounds") for s in wb))
print("rounds within 6 of our core before build:", q(s["born"] - s["within6_since"] if s.get("within6_since") is not None else None for s in wb))
print("builder came from:", Counter(s["builder_born"][2].split(" d_")[0] for s in wb if s.get("builder_born")))
print("spikes per enemy builder (near core):", Counter(Counter((s["game"], s["builder"]) for s in wb).values()))
print("d_core:", Counter(s["d_core"] for s in near_all), "beside inlet:", sum(1 for s in near_all if s["beside_inlet"]))
print("kills of near spikes:", q(s["kills"] for s in near_all), "first kill after born:", q(s["first_kill"] - s["born"] if s["first_kill"] else None for s in near_all))
print("lifetime (died-born):", q(s["died"] - s["born"] if s["died"] is not None else None for s in near_all), "alive at end:", sum(1 for s in near_all if s["died"] is None))
print("hits taken by source:", sum((Counter(s["hits_taken"]) for s in near_all), Counter()))
nb_at_b = Counter()
nb_act = Counter()
for s in wb:
    close = [nb for nb in s["our_builders_near"] if max(abs(nb["pos_b"][0] - s["tile"][0]), abs(nb["pos_b"][1] - s["tile"][1])) <= 5]
    nb_at_b[len(close) > 0] += 1
    for nb in close:
        for a in nb["acts"]:
            if a[0] >= s["born"] - 3:
                nb_act[a[1].split(":")[0] + (":" + a[1].split(":")[1] if ":" in a[1] else "")] += 1
print("our builder within 5 of site at build round:", dict(nb_at_b), "their actions b-3..b+4:", dict(nb_act))
hist = Counter()
for s in wb:
    st, site = tuple(s["stand"]), tuple(s["tile"])
    for k, t, b, d, kl in s["our_history_site_stand"]:
        alive = d is None or d >= s["born"]
        hist[("site" if tuple(t) == site else "stand", k, "alive@b" if alive else "gone@b")] += 1
print("our buildings ever on site/stand before build:", dict(hist))
stand_kind = Counter()
for s in wb:
    st = tuple(s["stand"])
    k = [h for h in s["our_history_site_stand"] if tuple(h[1]) == st and (h[3] is None or h[3] >= s["born"])]
    stand_kind[k[0][0] if k else "empty"] += 1
print("what stood on the stand tile at build round (ours):", dict(stand_kind))
print("continuous rounds within Chebyshev 5 of the site before build:", q(s.get("within5_of_site_rounds") for s in wb))
print("our spike / mine / barrier cost at build round:", q(s["our_cost_at_b"]["spike"] for s in wb), "|", q(s["our_cost_at_b"]["mine"] for s in wb),
      "|", q(s["our_cost_at_b"]["barrier"] for s in wb), "| our Ti stock then:", q(s["our_ti_at_b"] for s in wb))
print("our Ti stock >= spike cost at build round:", sum(1 for s in wb if s["our_ti_at_b"] >= s["our_cost_at_b"]["spike"]), "of", len(wb),
      "| >= mine cost:", sum(1 for s in wb if s["our_ti_at_b"] >= s["our_cost_at_b"]["mine"]))
print("site reuse: distinct sites", len({(s["game"], tuple(s["tile"])) for s in near_all}), "spikes", len(near_all))
idle_n = idle_r = bt = 0
inl = 0
for line in open(sys.argv[1]):
    g = json.loads(line)
    if g["win"]:
        continue
    bt += g["builders_total"]
    idle_n += len(g["idle_builders_60"])
    idle_r += sum(x[2] for x in g["idle_builders_60"])
    inl += len(g["own_noncv_on_inlet"])
print("self-inflicted: builders with a >=60-round stretch without build/heal/attack: %d of %d (%d builder-rounds); own non-conveyor buildings on our inlets: %d" % (idle_n, bt, idle_r, inl))
