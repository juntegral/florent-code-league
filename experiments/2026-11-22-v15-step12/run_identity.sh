#!/bin/bash
# Identity grid of review F4 (docs/architecture-v15.md 12): v14 and v15 entries (SHIP3 base, arm A, arm C) with
# cpu.soft_us fixed at 0 and at 10^9, against v4d and three threat probes, both seats, 10 maps, seed 1, --tle 0 (a turn
# cut by the time limit is not deterministic, R-CPU-01; review F4 turns it off for the 10^9 runs, used for both here).
# Scratch bot copies: mkbots.py. Replays: $RG_KEEP (outside the repo).
set -u
cd "$(dirname "$0")/../.."
S=${S:?scratch dir}
export RG_KEEP=$S/replays RG_BOTS=$S/bots/
E=experiments/2026-11-22-v15-step12
OPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/siege_drain.py,bots/_probe/early_sentinel.py
MAPS=senja,fano,dovre,hallands,tjorn,heimaey,oresund,bank/b10_rot_30x20,bank/b48_rot_20x14_isl,bank/b233_mx_26x26_isl
for soft in s0 s9; do
  for v in v14 v15; do
    A=$S/bots/$v/id_base_$soft.py,$S/bots/$v/id_A_$soft.py,$S/bots/$v/id_C_$soft.py
    echo "== $v $soft"
    python3 -I $E/rungames15.py $E/id_${v}_${soft}.jsonl --grid $A $OPP $MAPS 1 --swap --tle 0 || echo "EXIT $?"
  done
done
