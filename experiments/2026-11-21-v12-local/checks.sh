#!/bin/sh
# v12 local checks (design registered first: docs/selection-argument-3.md, commit 5dd2a13; sections 5.5, 6.1, 11). From the
# repository root. Every game: .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0
# --replay <file>). At most 2 worker processes (rungames.py caps RG_JOBS at 2). Sealed maps are refused by rungames.py;
# bank maps only from the select group (loop/PROTOCOL.md:24). Replays and stderr logs go to the scratch folder, not to git.
E=experiments/2026-11-21-v12-local
S=${V12_KEEP:-/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v12}
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
BANK=bank/b10_rot_30x20,bank/b12_rot_12x16,bank/b17_mx_28x28,bank/b26_my_22x22,bank/b076_rot_32x24,bank/b250_mx_27x27,bank/b283_rot_25x25
SIEGE=bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py,bots/v4d/c_report.py
part=${1:-all}
if [ $part = d1 ] || [ $part = all ]; then
  # diagnosis 1 (5.5 item 1): the base with event logging (every new switch off = v11 SHIP) against the siege dolls and v4d
  RG_KEEP=$S/d1 RG_LOG=$S/d1 python3 -I $E/rungames.py $E/d1_games.jsonl --grid bots/v12/c_log_base.py $SIEGE $COMBAT,$BANK 1 --swap > $E/d1_games.txt
  python3 -I $E/diag1.py $E/d1_games.jsonl > $E/diag1.txt
fi
if [ $part = d2 ] || [ $part = all ]; then
  # diagnosis 2 (5.5 item 2): the v10 local games with line.duel, re-made (bots/v10 unmodified; the same grids as
  # experiments/2026-11-21-v10-local/checks.sh b: c_report_duel seat A against the four opponents, c_report_all both seats
  # against the six probes and v4d), replays kept; diag2.py attributes every duel
  P10=bots/_probe/entrance_blocker.py,bots/_probe/spike_raider.py,bots/_probe/spike_mine.py,bots/_probe/early_sentinel.py,bots/_probe/core_rusher.py,bots/_probe/siege_drain.py
  RG_KEEP=$S/d2 python3 -I $E/rungames.py $E/d2_addon.jsonl --grid bots/v10/c_report_duel.py bots/_probe/spike_mine.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py,bots/v4d/c_report.py $COMBAT 1 > $E/d2_addon.txt
  RG_KEEP=$S/d2 python3 -I $E/rungames.py $E/d2_all.jsonl --grid bots/v10/c_report_all.py $P10,bots/v4d/c_report.py $COMBAT 1 --swap > $E/d2_all.txt
  python3 -I $E/diag2.py $E/d2_addon.jsonl $E/d2_all.jsonl > $E/diag2.txt
fi
