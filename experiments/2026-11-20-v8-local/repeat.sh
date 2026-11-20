#!/bin/sh
# Post-hoc (after checks.txt scored L4 as falsified): the starter is unseeded, so the single timetable of (c) mixes the
# switch with starter luck. Three more runs of v4d and of v8 (lean on) against starter, combat maps, both seats, seed 1.
E=experiments/2026-11-20-v8-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
for i in 1 2 3; do
  python3 -I $E/rungames.py $E/r_v8_$i.jsonl --grid bots/v8/c_report.py bots/starter $COMBAT 1 --swap > $E/r_v8_$i.txt
  python3 -I $E/rungames.py $E/r_v4d_$i.jsonl --grid bots/v4d/c_report.py bots/starter $COMBAT 1 --swap > $E/r_v4d_$i.txt
done
