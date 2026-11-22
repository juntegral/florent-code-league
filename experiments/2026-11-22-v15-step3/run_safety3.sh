#!/bin/bash
# Safety of the committed v15 entries after step 3 (not an identity test): report/log entries (SHIP3 base, arm A, arm C,
# the "duel2 off" diagnosis, the clean-off diagnosis) x {v4d, spike_raider} x 3 maps x both seats, default cpu.soft_us,
# --tle 10 (the house rule): exit codes, tracebacks, caught exceptions (V3 report lines), timed-out turns, max unit-turn
# time.   S=<scratch> STAGE=<name> run_safety3.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-22-v15-step3
export RG_KEEP=${S:?scratch}/replays_safety_${STAGE:?stage} RG_BOTS=
python3 -I $E/rungames15.py $E/safety_${STAGE}.jsonl --grid \
  bots/v15/c_report_base.py,bots/v15/c_report.py,bots/v15/c_report_armC.py,bots/v15/c_log_noduel2.py,bots/v15/c_log_duel_off.py \
  bots/v4d/main.py,bots/_probe/spike_raider.py senja,dovre,tjorn 1 --swap --tle 10 || echo "EXIT $?"
