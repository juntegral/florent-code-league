#!/bin/sh
# v14 local checks (design: docs/selection-argument-7.md 11 as amended in 13.2-13.3; build instructions of the main
# session, docs/decisions.md 2026-11-22 14:xx). From the repository root. Every game: .venv/bin/fcode run A B
# maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <file>). At most 2 worker processes
# (RG_JOBS=2; rungames.py caps it at 2). Sealed maps and the verdict maps (lofoten, samso, inari) are refused by
# rungames.py; inari is allowed only in part i (identity), never for scenes. Bank maps only from the select group
# (loop/PROTOCOL.md:24). Replays and stderr logs go to the scratch folder, not to git. resume.py runs every grid in both
# seats (it also finishes a grid stopped from outside).
E=experiments/2026-11-22-v14-local
S=${V14_KEEP:-/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v14}
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey
BANK=bank/b10_rot_30x20,bank/b12_rot_12x16,bank/b17_mx_28x28,bank/b26_my_22x22,bank/b076_rot_32x24,bank/b250_mx_27x27,bank/b283_rot_25x25
OPP=bots/v4d/c_report.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py,bots/_probe/spike_mine.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py
B=bots/v14
export RG_JOBS=2
part=${1:-all}
if [ $part = i ] || [ $part = all ]; then
  # identity: (1) the base entries (every new switch off) against v13 SHIP3 (bots/v13/main.py), every opponent, the combat
  # maps; (2) per arm, main = c_report (= c_log) against v4d on the combat maps; (3) the economy maps oresund and inari
  # (scripted / pit maps: claim.* and the posture must not act there; arm C's volt.first off may)
  python3 -I $E/resume.py $E/i_ident.jsonl bots/v13/main.py,$B/main_base.py,$B/c_report_base.py $OPP $COMBAT 1 > $E/i_ident.log
  python3 -I $E/resume.py $E/i_main.jsonl $B/main.py,$B/c_report.py,$B/c_log.py,$B/main_armA.py,$B/c_report_armA.py,$B/main_armC.py,$B/c_report_armC.py,$B/c_log_armC.py bots/v4d/c_report.py $COMBAT 1 > $E/i_main.log
  RG_VERDICT_OK=inari python3 -I $E/resume.py $E/i_eco.jsonl bots/v13/main.py,$B/main_base.py,$B/main.py,$B/main_armC.py,$B/c_report_first.py bots/v4d/c_report.py oresund,inari 1 > $E/i_eco.log
  python3 -I $E/identity14.py $E/i_*.jsonl > $E/i_identity.txt
fi
if [ $part = s ] || [ $part = all ]; then
  # scene games (behaviour checks and the won-games protection count, report only): the base, arm A, arm C and claim.first
  # alone, all with the event log, against the threat bots, v4d and v13 SHIP3 on the combat maps and the bank's select maps
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_grid.jsonl $B/c_log_base.py,$B/c_log.py,$B/c_log_armC.py,$B/c_log_first.py $OPP,bots/v13/main.py $COMBAT,$BANK 1 > $E/s_grid.log
  python3 -I $E/scene14.py $S/s $E/s_grid*.jsonl > $E/scene.txt
  python3 -I $E/compare14.py $E/s_grid*.jsonl > $E/compare.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I $E/cpu_solo.py > $E/cpu_solo.txt
  python3 -I tools/upload_lint.py bots/v14 > $E/lint.txt
fi
