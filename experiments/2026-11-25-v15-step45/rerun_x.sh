#!/bin/bash
# Reruns of the one claim-stage X pair that differed (v15 id_X_s0 vs siege_drain, fano, seat A, seed 1, --tle 0): the
# claim copy of v15 twice more and the strike copy twice (same command as the grid), plus the v14 copy once more.
#   S=<scratch> rerun_x.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-v15-step45
for k in 1 2; do
  export RG_KEEP=${S:?scratch}/rerun_x_$k
  RG_BOTS=$S/bots_claim/ python3 -I $E/rungames15.py $E/rerun_x.jsonl --grid $S/bots_claim/v15/id_X_s0.py,$S/bots_claim/v14/id_X_s0.py bots/_probe/siege_drain.py fano 1 --tle 0 || echo "EXIT $?"
  RG_BOTS=$S/bots_strike/ python3 -I $E/rungames15.py $E/rerun_x.jsonl --grid $S/bots_strike/v15/id_X_s0.py bots/_probe/siege_drain.py fano 1 --tle 0 || echo "EXIT $?"
done
