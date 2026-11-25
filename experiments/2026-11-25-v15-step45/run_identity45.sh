#!/bin/bash
# Identity grid of v15 steps 4-5 (dec_claim, dec_strike): the v15 identity entries (SHIP3 base, arm A, arm C; cpu.soft_us
# 0 and 10^9) against v4d and three threat probes, both seats, 10 maps, seed 1, --tle 0. The v14 twins of base/A/C are
# the step 1-2 runs (experiments/2026-11-22-v15-step12/id_v14_s{0,9}.jsonl: bots/v14 is byte-equal to the copy they ran,
# v14_copy_check.txt). With X=1 also the switch-mix entry X (s0) on both bots (new v14 games: no earlier twin).
#   S=<scratch> STAGE=<name> [SETS="base A C"] [SOFTS="s0 s9"] [X=1 [X_VERS="v15"]] run_identity45.sh
set -u
cd "$(dirname "$0")/../.."
S=${S:?scratch dir}; STAGE=${STAGE:?stage}
B=$S/bots_$STAGE
export RG_KEEP=$S/replays_$STAGE RG_BOTS=$B/
E=experiments/2026-11-25-v15-step45
OPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/siege_drain.py,bots/_probe/early_sentinel.py
MAPS=${MAPS:-senja,fano,dovre,hallands,tjorn,heimaey,oresund,bank/b10_rot_30x20,bank/b48_rot_20x14_isl,bank/b233_mx_26x26_isl}
SETS=${SETS:-base A C}
for soft in ${SOFTS:-s0 s9}; do
  A=$(for k in $SETS; do printf "%s," $B/v15/id_${k}_$soft.py; done); A=${A%,}
  echo "== v15 $soft ($SETS)"
  python3 -I $E/rungames15.py $E/id_${STAGE}_v15_${soft}.jsonl --grid $A $OPP $MAPS 1 --swap --tle 0 || echo "EXIT $?"
done
if [ "${X:-0}" = 1 ]; then
  for v in ${X_VERS:-v15 v14}; do
    echo "== X $v s0"
    python3 -I $E/rungames15.py $E/id_${STAGE}_X_${v}_s0.jsonl --grid $B/$v/id_X_s0.py $OPP $MAPS 1 --swap --tle 0 \
      || echo "EXIT $?"
  done
fi
