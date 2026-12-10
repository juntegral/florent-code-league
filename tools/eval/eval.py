#!/usr/bin/env python3
"""Judge for Florent: is HEAD stronger than BASE?  (core: harness/eval, design: harness/eval/DESIGN.md)

  python3 -I tools/eval/eval.py BASE HEAD [options]        e.g.  HEAD:bots/v15 HEAD:bots/v16
  python3 -I tools/eval/eval.py sameplay OLD_TOOL_KEY      replay a sample of a set-aside cache, trust it if identical
  python3 -I tools/eval/eval.py keys                       current tool key, trusted and set-aside keys
A candidate is REV or REV:PATH (default path bots/v16). Exit 0 HEAD stronger, 1 not, 2 undecided, 3 broken.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from florent import FlorentAdapter  # noqa: E402
from harness.eval import judge  # noqa: E402

# elo1 (normalized Elo of H1) for this map pool: the smallest bound whose test still decides before the 349 maps run
# out in at least 9 of 10 runs at elo0 and at elo1 (oc_sim.py, harness/eval/DESIGN.md 4.3).
DEFAULTS = {"elo1": 35.0, "seed": 1, "sample": 60,
            "cache": os.path.join(os.path.expanduser("~"), ".cache", "judge-eval", "florent")}

if __name__ == "__main__":
    sys.exit(judge.main(FlorentAdapter(), defaults=DEFAULTS))
