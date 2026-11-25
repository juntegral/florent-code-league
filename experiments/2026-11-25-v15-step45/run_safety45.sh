#!/bin/bash
# Safety of the committed v15 entries after the seeding step (not an identity test): report entries (SHIP3D, SHIP3
# base, arm A, arm C) x {v4d, spike_raider} x 3 maps x both seats, the entries' own cpu.soft_us, --tle 10 (the house
# rule): exit codes, tracebacks, caught exceptions (V3 report lines), timed-out turns, max unit-turn time.
#   S=<scratch> STAGE=<name> run_safety45.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-v15-step45
export RG_KEEP=${S:?scratch}/replays_safety_${STAGE:?stage} RG_BOTS=
python3 -I $E/rungames15.py $E/safety_${STAGE}.jsonl --grid \
  bots/v15/c_report_ship3d.py,bots/v15/c_report_base.py,bots/v15/c_report.py,bots/v15/c_report_armC.py \
  bots/v4d/main.py,bots/_probe/spike_raider.py senja,dovre,tjorn 1 --swap --tle 10 || echo "EXIT $?"
