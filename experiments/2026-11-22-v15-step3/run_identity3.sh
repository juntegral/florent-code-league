#!/bin/bash
# Identity grid of v15 step 3 after one module (docs/architecture-v15.md 12 item 3; review F4): the v15 identity entries
# (SHIP3 base, arm A, arm C; cpu.soft_us 0 and 10^9) against v4d and three threat probes, both seats, 10 maps, seed 1,
# --tle 0. The v14 twins are the step 1-2 runs (experiments/2026-11-22-v15-step12/id_v14_s{0,9}.jsonl: bots/v14 is
# byte-equal to the copy they ran, mkbots3.py / README). With NODUEL2=1 also the "duel2 off" entries (v14 and v15) and
# the v15 clean-off entry (s0 only, no twin).
#   S=<scratch> STAGE=<name> [NODUEL2=1] [SETS="base A C"] [MAPS=...] run_identity3.sh
set -u
cd "$(dirname "$0")/../.."
S=${S:?scratch dir}; STAGE=${STAGE:?stage}
B=$S/bots_$STAGE
export RG_KEEP=$S/replays_$STAGE RG_BOTS=$B/
E=experiments/2026-11-22-v15-step3
OPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/siege_drain.py,bots/_probe/early_sentinel.py
MAPS=${MAPS:-senja,fano,dovre,hallands,tjorn,heimaey,oresund,bank/b10_rot_30x20,bank/b48_rot_20x14_isl,bank/b233_mx_26x26_isl}
SETS=${SETS:-base A C}
for soft in s0 s9; do
  A=$(for k in $SETS; do printf "%s," $B/v15/id_${k}_$soft.py; done); A=${A%,}
  echo "== v15 $soft ($SETS)"
  python3 -I $E/rungames15.py $E/id_${STAGE}_v15_${soft}.jsonl --grid $A $OPP $MAPS 1 --swap --tle 0 || echo "EXIT $?"
done
if [ "${NODUEL2:-0}" = 1 ]; then
  for soft in s0 s9; do
    for v in v14 v15; do
      echo "== nd2 $v $soft"
      python3 -I $E/rungames15.py $E/id_${STAGE}_nd2_${v}_${soft}.jsonl --grid $B/$v/id_nd2_$soft.py $OPP $MAPS 1 --swap --tle 0 \
        || echo "EXIT $?"
    done
  done
  echo "== off v15 s0"
  python3 -I $E/rungames15.py $E/id_${STAGE}_off_v15_s0.jsonl --grid $B/v15/id_off_s0.py $OPP $MAPS 1 --swap --tle 0 || echo "EXIT $?"
fi
