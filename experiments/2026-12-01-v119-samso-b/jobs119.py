"""Job lists for experiments/2026-12-01-v117-zone-guard-rollout/run117.py (docs/build-v119-samso-b-clankers-2026-12-01.md).
  python3 -I jobs119.py ARM BASE MAP SEAT SEED... [--pups] [--arch] [--opps rusht,cutt,...]
    --pups   the Clankers puppets of that cell (PUPS below)
    --arch   RUSHT / CUTT / mirror / SPIKER (or --opps)"""
import sys

PUPS = {
    ("samso", "B"): ["2026-12-01-v95-clankers-mines~clm70b_samso_B", "2026-12-01-v117-zone-guard-rollout~clk78_samso_B",
                     "2026-12-01-v117-zone-guard-rollout~clk79_samso_B", "2026-12-01-v117-zone-guard-rollout~clk78b_samso_B",
                     "2026-12-01-v94-ring~clk68_samso_B", "2026-11-30-gauntlet~clankers_samso_B"],
}


def main():
    a = sys.argv[1:]
    arm, base, m, seat = a[0], a[1], a[2], a[3]
    seeds = [x for x in a[4:] if x.isdigit()]
    opps = []
    if "--pups" in a:
        opps += ["pup:" + p for p in PUPS[(m, seat)]]
    if "--arch" in a:
        opps += ["rusht", "cutt", "mirror", "spiker"]
    if "--opps" in a:
        opps += a[a.index("--opps") + 1].split(",")
    for o in opps:
        for s in seeds:
            for f in (arm, base):
                print(f, o, m, seat, s)


if __name__ == "__main__":
    main()
