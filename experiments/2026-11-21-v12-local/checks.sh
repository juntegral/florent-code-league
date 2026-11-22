#!/bin/sh
# v12 local checks (design registered first: docs/selection-argument-3.md, commit 5dd2a13; sections 5.5, 6.1, 11). From the
# repository root. Every game: .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0
# --replay <file>). At most 2 worker processes (rungames.py caps RG_JOBS at 2); from 13.2 (the main session runs the G8
# comparison at the same time) every part below d2 runs with RG_JOBS=1. Sealed maps are refused by rungames.py;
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
OPP=bots/v4d/c_report.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py,bots/_probe/spike_mine.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py
export RG_JOBS=1
if [ $part = a ] || [ $part = all ]; then
  # identity (11 check 1): v11 SHIP (bots/v11/main.py) and the v12 base entries against v4d and the threat bots, combat
  # maps, both seats (a_ident: the rows done before 13.2 stand, the base path did not change; a_ident2 = the rest);
  # main.py, c_report.py and the log entries against v4d; every v12 entry on the economy maps (oresund, inari)
  python3 -I $E/rungames.py $E/a_ident2.jsonl $(python3 -I $E/missing.py $E/a_ident.jsonl bots/v11/main.py,bots/v12/main_base.py,bots/v12/c_report_base.py $OPP $COMBAT 1) > $E/a_ident2.txt
  python3 -I $E/rungames.py $E/a_main.jsonl --grid bots/v12/main.py,bots/v12/c_report.py,bots/v12/c_log_s.py,bots/v12/c_log_sbase.py bots/v4d/c_report.py $COMBAT 1 --swap > $E/a_main.txt
  python3 -I $E/rungames.py $E/a_eco.jsonl --grid bots/v11/main.py,bots/v12/main_base.py,bots/v12/c_report_base.py,bots/v12/main.py,bots/v12/c_report.py,bots/v12/c_report_recall.py,bots/v12/c_report_hold2.py bots/v4d/c_report.py oresund,inari 1 --swap > $E/a_eco.txt
  python3 -I $E/identity.py $E/a_ident.jsonl $E/a_ident2.jsonl $E/a_main.jsonl $E/a_eco.jsonl > $E/a_identity.txt
fi
if [ $part = s ] || [ $part = all ]; then
  # scene games (11 check 3, 13.2): the first candidate and the base against v4d, v11 SHIP and the threat bots
  # (loop/opponents.json threat_probe + siege_drain) on the combat maps and the bank's select combat maps; the add-ons
  # against the same opponents on the combat maps and against v4d, spike_raider and entrance_blocker on the bank maps
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/rungames.py $E/s_games.jsonl --grid bots/v12/c_log_s.py,bots/v12/c_log_sbase.py $OPP,bots/v11/c_report.py $COMBAT,$BANK 1 --swap > $E/s_games.txt
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/rungames.py $E/s_addon.jsonl --grid bots/v12/c_log_recall.py,bots/v12/c_log_hold2.py $OPP,bots/v11/c_report.py $COMBAT 1 --swap > $E/s_addon.txt
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/rungames.py $E/s_addon_bank.jsonl --grid bots/v12/c_log_recall.py,bots/v12/c_log_hold2.py bots/v4d/c_report.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py $BANK 1 --swap > $E/s_addon_bank.txt
  python3 -I $E/scene.py $E/s_games.jsonl $E/s_addon.jsonl $E/s_addon_bank.jsonl > $E/scene.txt
fi
if [ $part = g4 ] || [ $part = all ]; then
  # 13.2 G4: games where ring.hold2 placed a conveyor, against v11 SHIP in the same pairing: connected harvesters to 0
  RG_KEEP=$S/g4 python3 -I $E/rungames.py $E/g4_v11.jsonl $(python3 -I $E/g4.py specs $E/s_addon*.jsonl) > $E/g4_v11.txt
  python3 -I $E/g4.py compare $E/s_addon*.jsonl $E/g4_v11.jsonl > $E/g4.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I $E/cpu_solo.py > $E/c_cpu_solo.txt
  python3 -I tools/upload_lint.py bots/v12 > $E/c_lint.txt
fi
if [ $part = d1v ] || [ $part = all ]; then
  # diagnosis 1 again with the first candidate (c_log: FIRST + the event log + diagnosis-1 events) on the same games: are
  # the bare-shooter scenes and their causes gone? (a check of the fixes, not an evaluation)
  RG_KEEP=$S/d1v RG_LOG=$S/d1v python3 -I $E/rungames.py $E/d1v_games.jsonl --grid bots/v12/c_log.py $SIEGE $COMBAT,$BANK 1 --swap > $E/d1v_games.txt
  python3 -I $E/diag1.py $E/d1v_games.jsonl > $E/diag1v.txt
fi
if [ $part = a2 ]; then
  # the economy grid stopped after 18 of its 28 games without an error line (run of 2026-11-21 23:56); the rest
  python3 -I $E/resume.py $E/a_main.jsonl bots/v12/main.py,bots/v12/c_report.py,bots/v12/c_log_s.py,bots/v12/c_log_sbase.py bots/v4d/c_report.py $COMBAT 1
  python3 -I $E/resume.py $E/a_eco.jsonl bots/v11/main.py,bots/v12/main_base.py,bots/v12/c_report_base.py,bots/v12/main.py,bots/v12/c_report.py,bots/v12/c_report_recall.py,bots/v12/c_report_hold2.py bots/v4d/c_report.py oresund,inari 1
  python3 -I $E/identity.py $E/a_ident.jsonl $E/a_ident2.jsonl $E/a_main*.jsonl $E/a_eco*.jsonl > $E/a_identity.txt
fi
if [ $part = sr ]; then
  # finish the scene grids stopped from outside (resume.py), then the scene reading over every row file
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_games.jsonl bots/v12/c_log_s.py,bots/v12/c_log_sbase.py $OPP,bots/v11/c_report.py $COMBAT,$BANK 1
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_addon.jsonl bots/v12/c_log_recall.py,bots/v12/c_log_hold2.py $OPP,bots/v11/c_report.py $COMBAT 1
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_addon_bank.jsonl bots/v12/c_log_recall.py,bots/v12/c_log_hold2.py bots/v4d/c_report.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py $BANK 1
  python3 -I $E/scene.py $E/s_games*.jsonl $E/s_addon*.jsonl > $E/scene.txt
fi
if [ $part = d1vr ]; then
  RG_KEEP=$S/d1v RG_LOG=$S/d1v python3 -I $E/resume.py $E/d1v_games.jsonl bots/v12/c_log.py $SIEGE $COMBAT,$BANK 1
  python3 -I $E/diag1.py $E/d1v_games*.jsonl > $E/diag1v.txt
fi
if [ $part = b ]; then
  # after the local verdict (docs/decisions.md af21cc0): SHIP2 = SHIP + turret.hold + line.duel2 is main.py / c_report.py;
  # the re-duel fix is in line.duel2 only (linedef.observe). Identity: the base entries again (the code changed) against
  # the v11 SHIP rows of a_ident*; SHIP2 main = c_report = c_log_s2; economy maps. Scenes: c_log_s2 on the 210 pairings of
  # s_games (the base rows c_log_sbase are reused)
  python3 -I $E/resume.py $E/b_ident.jsonl bots/v12/main_base.py,bots/v12/c_report_base.py $OPP $COMBAT 1
  python3 -I $E/resume.py $E/b_main.jsonl bots/v12/main.py,bots/v12/c_report.py,bots/v12/c_log_s2.py bots/v4d/c_report.py $COMBAT 1
  python3 -I $E/resume.py $E/b_eco.jsonl bots/v12/main_base.py,bots/v12/c_report_base.py,bots/v12/main.py,bots/v12/c_report.py bots/v4d/c_report.py oresund,inari 1
  python3 -I $E/identity2.py $E/a_ident.jsonl $E/a_ident2.jsonl $E/a_eco*.jsonl $E/b_ident*.jsonl $E/b_main*.jsonl $E/b_eco*.jsonl > $E/b_identity.txt
  RG_KEEP=$S/b RG_LOG=$S/b python3 -I $E/resume.py $E/b_scene.jsonl bots/v12/c_log_s2.py $OPP,bots/v11/c_report.py $COMBAT,$BANK 1
  python3 -I $E/scene.py $E/b_scene*.jsonl $E/s_games*.jsonl > $E/b_scene.txt
  python3 -I $E/compare2.py $E/b_scene*.jsonl $E/s_games*.jsonl > $E/b_compare.txt
fi
