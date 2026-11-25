#!/bin/bash
# Seeding step test (c): the switch-on entry DA (SHIP3D + MARK) and the switch-off entry Doff (SHIP3D + DUEL_CLEAN_OFF
# + MARK), cpu.soft_us 10^9, against v4d and three threat probes, both seats, the 10 maps of the identity grid, seed 1,
# --tle 0.   S=<scratch> run_switch45.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-v15-step45
B=${S:?scratch}/bots_seed
export RG_KEEP=$S/replays_switch RG_BOTS=$B/
OPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/siege_drain.py,bots/_probe/early_sentinel.py
MAPS=senja,fano,dovre,hallands,tjorn,heimaey,oresund,bank/b10_rot_30x20,bank/b48_rot_20x14_isl,bank/b233_mx_26x26_isl
for k in DA Doff; do
  python3 -I $E/rungames15.py $E/switch_${k}.jsonl --grid $B/v15/id_${k}_s9.py $OPP $MAPS 1 --swap --tle 0 || echo "EXIT $?"
done
