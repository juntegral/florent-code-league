"""Jobs for the target cells. python3 -I mkjobs.py OUT.txt ARM SEEDS(1-3) [DONE.jsonl ...]
Target cells (server worst, docs/build-v135-relink-2026-12-02.md 1.2): dovre B, samso B, hallands B, sognefjord B, each
against rusht / cutt / mirror / spiker / sentry and the puppets listed; ARM and base for every seed, skipping a (us, opp,
map, seat, seed) already in a DONE file."""
import json, sys

CELLS = {
    ("dovre", "B"): ["clk71_dovre_B", "clk78c_dovre_B", "clk79_dovre_B", "clk80_dovre_B", "tf78_dovre_B", "tf71_dovre_B",
                     "mer61k_dovre_B"],
    ("samso", "B"): ["clk79_samso_B", "clk78b_samso_B", "clm70b_samso_B", "clk68_samso_B"],
    ("hallands", "B"): ["clk85_hallands_B", "clk78_hallands_B", "tf88_hallands_B", "fab87_hallands_B", "pan69_hallands_B",
                        "clm71b_hallands_B"],
    ("sognefjord", "B"): ["clk71b_sognefjord_B", "tf88b_sognefjord_B", "tf85b_sognefjord_B", "pan69_sognefjord_B",
                          "clm70b_sognefjord_B", "o1_sognefjord_B"],
}
out, arm, seeds = sys.argv[1], sys.argv[2], sys.argv[3]
a, b = (int(x) for x in seeds.split("-"))
done = set()
for f in sys.argv[4:]:
    for l in open(f):
        d = json.loads(l)
        done.add((d["us"], d["opp"], d["map"], d["seat"], d["seed"]))
n = 0
with open(out, "w") as fo:
    for seed in range(a, b + 1):
        for (m, s), pups in CELLS.items():
            for o in ["rusht", "cutt", "mirror", "spiker", "sentry"] + ["pup:" + p for p in pups]:
                for us in ("base", arm):
                    if (us, o, m, s, seed) in done:
                        continue
                    fo.write("%s %s %s %s %d\n" % (us, o, m, s, seed))
                    n += 1
print(n)
