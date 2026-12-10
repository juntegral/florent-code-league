#!/usr/bin/env python3
"""Judge for Florent: is HEAD stronger than BASE?  (core: harness/eval, design: harness/eval/DESIGN.md)

  python3 -I tools/eval/eval.py BASE HEAD [options]        e.g.  HEAD:bots/v15 HEAD:bots/v16
  python3 -I tools/eval/eval.py sameplay OLD_TOOL_KEY      replay a sample of a set-aside cache, trust it if identical
  python3 -I tools/eval/eval.py keys                       current tool key, trusted and set-aside keys
A candidate is REV or REV:PATH (default path bots/v16). Exit 0 HEAD stronger, 1 not, 2 undecided, 3 broken.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))      # repo root, for harness.eval

# elo1 (normalized Elo of H1) for this map pool: the smallest bound whose test still decides before the 349 maps run
# out in at least 9 of 10 runs at elo0 and at elo1 (oc_sim.py, harness/eval/DESIGN.md 4.2). The same-play sample is
# the core's default (SAMEPLAY_SAMPLE, DESIGN 5.3).
DEFAULTS = {"elo1": 50.0, "seed": 1,
            "cache": os.path.join(os.path.expanduser("~"), ".cache", "judge-eval", "florent")}


def make_adapter():
    from florent import FlorentAdapter      # imported here so that a failing import is reported by judge.main (exit 3)
    return FlorentAdapter()


if __name__ == "__main__":
    try:
        from harness.eval import judge
    except Exception as e:      # the core itself cannot load: broken (exit 3), never a verdict code
        print("eval: broken: cannot import harness.eval: %s: %s (exit 3)" % (type(e).__name__, e), file=sys.stderr)
        sys.exit(3)
    sys.exit(judge.main(make_adapter, defaults=DEFAULTS))
