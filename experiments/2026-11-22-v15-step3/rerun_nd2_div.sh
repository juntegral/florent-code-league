#!/bin/bash
# The one nd2 pair that differed (id_nd2_s0, seat B, spike_raider, bank/b10_rot_30x20, seed 1): run the v14 and the v15
# game twice more each, same command, and compare every replay with the first v14 replay (identity15-style fidelity).
cd "$(dirname "$0")/../.."
E=experiments/2026-11-22-v15-step3
B=${S:?scratch}/bots_line
export RG_KEEP=$S/replays_nd2_rerun RG_BOTS=$B/
for k in 1 2; do
  for v in v14 v15; do
    RG_KEEP=$S/replays_nd2_rerun/$k python3 -I $E/rungames15.py $E/nd2_rerun.jsonl --grid bots/_probe/spike_raider.py \
      $B/$v/id_nd2_s0.py bank/b10_rot_30x20 1 --tle 0 || echo "EXIT $?"
  done
done
