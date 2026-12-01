"""Job lists for run117.py (docs/build-v117-zone-guard-rollout-2026-12-01.md).
  python3 -I jobs117.py pups ARM BASE SEED...          top-team puppets of the CELLS (Clankers, Merch Trader, Fable
                                                       Maximus, Pantheon, TF), both folders
  python3 -I jobs117.py arch ARM BASE SEED... [--cells m:s,...]   RUSHT / CUTT / mirror / SPIKER on the CELLS
  python3 -I jobs117.py list SLUGFILE ARM BASE SEED...  the puppets named in SLUGFILE (one "pup MAP SEAT" a line)
CELLS: the walkable cells we lose to the top teams (ops/scoreboard_rows.jsonl since v60, cells.py of the write-up), less
heimaey A (its wins hang on a ring diagonal bug), the sealed maps, sognefjord, fano A (live), samso A, hallands B."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CELLS = ["tjorn:A", "tjorn:B", "dovre:A", "dovre:B", "aland:A", "aland:B", "senja:A", "senja:B", "lofoten:A",
         "lofoten:B", "gotland:A", "gotland:B", "heimaey:B"]
TOP = ("clk", "clankers", "clm", "mer", "merch", "fab", "fable", "pan", "pantheon", "tf")
NEWER = ["2026-12-01-v107-deny", "2026-12-01-v97-aland-senja", "2026-12-01-v95-clankers-mines", "2026-12-01-v94-ring",
         "2026-12-01-v89-dovre", "2026-11-30-v81-tjorn", "2026-11-30-v80-tjorn", "2026-11-30-v78-cells",
         "2026-11-30-v77-newtf", "2026-11-30-gauntlet"]     # a slug found in several dirs: the first of these


def pups(cells):
    out = {}
    for d in NEWER:
        for p in sorted(glob.glob(os.path.join(ROOT, "experiments", d, "puppets", "*.json.gz"))):
            slug = os.path.basename(p)[:-8]
            t, m, s = slug.rsplit("_", 2)
            if "%s:%s" % (m, s) not in cells or not any(t.startswith(x) for x in TOP) or t.startswith(("cfd", "cse")):
                continue
            if slug not in out:
                out[slug] = (d, m, s)
    return out


def main():
    mode, arm, base = sys.argv[1], sys.argv[2], sys.argv[3]
    cells = CELLS
    if "--cells" in sys.argv:
        cells = sys.argv[sys.argv.index("--cells") + 1].split(",")
    seeds = [a for a in sys.argv[4:] if a.isdigit()]
    if mode == "pups":
        for slug, (d, m, s) in sorted(pups(cells).items(), key=lambda kv: (kv[1][1], kv[1][2], kv[0])):
            for sd in seeds:
                for f in (arm, base):
                    print(f, "pup:%s~%s" % (d, slug), m, s, sd)
    elif mode == "arch":
        for c in cells:
            m, s = c.split(":")
            for o in ("rusht", "cutt", "mirror", "spiker"):
                for sd in seeds:
                    for f in (arm, base):
                        print(f, o, m, s, sd)
    elif mode == "list":
        seeds = [a for a in sys.argv[5:] if a.isdigit()]
        arm, base = sys.argv[3], sys.argv[4]
        for line in open(sys.argv[2]):
            f = line.split()
            if len(f) == 3:
                for sd in seeds:
                    for a in (arm, base):
                        print(a, f[0], f[1], f[2], sd)


if __name__ == "__main__":
    main()
