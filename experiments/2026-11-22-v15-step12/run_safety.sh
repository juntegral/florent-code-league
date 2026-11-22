#!/bin/bash
# Safety of the committed v15 entries with the report lines, default cpu.soft_us, --tle 10 (the house rule): exit codes,
# tracebacks, caught exceptions (V3 report lines), timed-out turns, max unit-turn time. Not an identity test.
cd "$(dirname "$0")/../.."
E=experiments/2026-11-22-v15-step12
export RG_KEEP=${S:?scratch}/replays_safety RG_BOTS=
python3 -I $E/rungames15.py $E/safety.jsonl --grid bots/v15/c_report_base.py,bots/v15/c_report.py,bots/v15/c_report_armC.py \
  bots/v4d/main.py senja,fano,dovre,hallands,tjorn,heimaey,oresund 1 --swap --tle 10 || echo "EXIT $?"
