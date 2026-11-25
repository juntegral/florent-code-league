#!/bin/bash
# Reruns of the three strike-stage s0 pairs that differed (identity_strike.txt), twice each, same command as the grid
# (the strike copy of v15, --tle 0).   S=<scratch> rerun_s0.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-v15-step45
B=${S:?scratch}/bots_strike
export RG_BOTS=$B/
for k in 1 2; do
  export RG_KEEP=$S/rerun_s0_$k
  python3 -I $E/rungames15.py $E/rerun_s0.jsonl --grid bots/_probe/spike_raider.py $B/v15/id_A_s0.py bank/b10_rot_30x20 1 --tle 0 || echo "EXIT $?"
  python3 -I $E/rungames15.py $E/rerun_s0.jsonl --grid $B/v15/id_C_s0.py,$B/v15/id_base_s0.py bots/_probe/siege_drain.py,bots/_probe/spike_raider.py heimaey,hallands 1 --tle 0 || echo "EXIT $?"
done
