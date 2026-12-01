"""Job lists for run110.py (docs/build-v110-zone-guard-2026-12-01.md).
  python3 -I jobs110.py ARM SEED [SEED ...] > JOBS      every puppet cell and RUSHT / CUTT / mirror / SPIKER / SENTRY on the
                                                        eight target maps, both seats
  python3 -I jobs110.py --base RES.jsonl ARM BASE       the BASE game of every ARM game in RES whose guard acted (a game
                                                        where the guard never acted is the base game: zguard returns False
                                                        before any action, checked in the write-up)"""
import json
import sys

PUPS = """tf68_fano_A clk69_fano_A pan67_fano_A clm70a_fano_A tfn_fano_A tf70_fano_B clk69_fano_B clm70b_fano_B tfn_fano_B
tf68_samso_A clk69_samso_A clm70a_samso_A tfm_samso_A clk68_samso_B clm70b_samso_B
clk68_hallands_A pan67_hallands_A clm70a_hallands_A tf70_hallands_B clk69_hallands_B pan69_hallands_B clm71b_hallands_B
pan67_heimaey_A clm66a_heimaey_A tf_heimaey_A pan69_heimaey_B clk69_heimaey_B clm69b_heimaey_B
tf69_sognefjord_A clk67_sognefjord_A clko1a_sognefjord_A fab69_sognefjord_A tf71_sognefjord_B clk71_sognefjord_B
pan69_sognefjord_B clko1b_sognefjord_B tf66_andoya_A tf69_andoya_B tf_gotland_A o1_gotland_A tf_gotland_B clm68b_gotland_B
clankers_tjorn_A o1_tjorn_A tf_tjorn_B clankers_tjorn_B""".split()
MAPS = ["fano", "samso", "hallands", "sognefjord", "heimaey", "andoya", "tjorn", "gotland"]
OPPS = ("rusht", "cutt", "mirror", "spiker", "sentry")


def fired(o):
    return (o.get("zg_spike", 0) + o.get("zg_mine", 0) + o.get("zg_go", 0) + o.get("zg_hold", 0)) > 0


def main():
    if sys.argv[1] == "--base":
        arm, base = sys.argv[3], sys.argv[4]
        for line in open(sys.argv[2]):
            o = json.loads(line)
            if o["us"] == arm and fired(o):
                print(base, o["opp"], o["map"], o["seat"], o["seed"])
        return
    arm = sys.argv[1]
    for sd in sys.argv[2:]:
        for p in PUPS:
            _t, m, s = p.rsplit("_", 2)
            print(arm, "pup:" + p, m, s, sd)
        for m in MAPS:
            for s in "AB":
                for o in OPPS:
                    print(arm, o, m, s, sd)


if __name__ == "__main__":
    main()
