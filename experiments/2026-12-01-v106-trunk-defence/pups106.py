"""List the Clankers / Merch puppets of the five trunk maps with the server result each script carries (fidelity check input).
python3 -I pups106.py"""
import glob
import gzip
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
P = ["experiments/2026-12-01-v87-sognefjord-clankers/puppets", "experiments/2026-12-01-v93-fano/puppets",
     "experiments/2026-12-01-v88-hallands-b/puppets", "experiments/2026-12-01-v95-clankers-mines/puppets",
     "experiments/2026-11-30-gauntlet/puppets", "experiments/2026-12-01-v98-others-defence/puppets",
     "experiments/2026-12-01-v94-ring/puppets"]
for d in P:
    for f in sorted(glob.glob(os.path.join(ROOT, d, "*.json.gz"))):
        n = os.path.basename(f)[:-8]
        if not any(m in n for m in ("sognefjord", "hallands", "heimaey", "fano", "gotland")):
            continue
        if not n.startswith(("clk", "clm", "mer", "clankers", "merch")):
            continue
        sc = json.loads(gzip.open(f).read())
        print(n, json.dumps({k: sc[k] for k in sc if k not in ("E", "own", "rounds", "bots", "throws", "react", "map")})[:220])
