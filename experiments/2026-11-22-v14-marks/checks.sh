#!/bin/sh
# v14 switch fire markers: checks (design: docs/change-process.md "스위치 작동 확인"). From the repository root.
# Games run with the harness of experiments/2026-11-22-v14-local (rungames.py, resume.py: --tle 10, at most 2 at a time).
E=experiments/2026-11-22-v14-marks
L=experiments/2026-11-22-v14-local
S=${V14M_KEEP:-/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v14m}
B=bots/v14
export RG_JOBS=2
MAPS=senja,fano,dovre,hallands,tjorn,heimaey,bank/b10_rot_30x20,bank/b12_rot_12x16,bank/b076_rot_32x24
OPP=bots/v4d/c_report.py,bots/_probe/spike_raider.py,bots/_probe/siege_drain.py
part=${1:-all}
if [ $part = i ] || [ $part = all ]; then
  # identity: marked entries (debug.mark on) against ref_A / ref_C (the same settings with debug.mark off)
  python3 -I $L/resume.py $E/i_A.jsonl $B/ref_A.py,$B/main.py,$B/c_report_armA.py,$B/c_log.py $OPP $MAPS 1 > $E/i_A.log
  python3 -I $L/resume.py $E/i_C.jsonl $B/ref_C.py,$B/main_armC.py,$B/c_report_armC.py,$B/c_log_armC.py $OPP $MAPS 1 > $E/i_C.log
  python3 -I $E/identity.py $E/i_A*.jsonl $E/i_C*.jsonl > $E/identity.txt
fi
if [ $part = k ] || [ $part = all ]; then
  # capture: one replay per arm, the SW lines decoded from the stdout events
  RG_KEEP=$S/k python3 -I $L/rungames.py $E/k.jsonl $B/main.py,bots/_probe/spike_raider.py,hallands,1 $B/main_armC.py,bots/_probe/spike_raider.py,senja,1 $B/main_armC.py,bots/v4d/c_report.py,hallands,1 $B/main.py,bots/v4d/c_report.py,tjorn,1 > $E/k.txt
  python3 -I $E/capture.py $S/k > $E/capture.txt
fi
if [ $part = u ] || [ $part = all ]; then
  # CPU alone (one game at a time): marked entry and its reference on the same games, max unit-turn time of the v14 seat
  (for a in ref_A main ref_C main_armC; do for m in hallands dovre bank/b076_rot_32x24; do for opp in bots/v4d/c_report.py bots/_probe/spike_raider.py; do
    RG_JOBS=1 python3 -I $L/rungames.py /tmp/cpu_$$.jsonl $B/$a.py,$opp,$m,1 $opp,$B/$a.py,$m,1
  done; done; done) > $E/cpu_solo.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I tools/upload_lint.py bots/v14 > $E/lint.txt
fi
