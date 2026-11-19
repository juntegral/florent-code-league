#!/bin/bash
# Regenerate the test replay (kept out of git by *.replay26): seat A (rush6 probe) destroys v1's core at round 109.
# Used by ops/test_intel.py and ops/test_challenge.py. Deterministic: both bots are seeded by the engine seed.
cd "$(dirname "$0")/../.." && .venv/bin/fcode run bots/_probe/rush6.py bots/v1 maps/dev/gen_my_16x16.map26 --seed 1 --tle 10 --json \
  --replay ops/fixtures/sample.replay26
