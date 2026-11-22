#!/bin/sh
# v13 local checks (design registered first: docs/selection-argument-5.md, 11 as amended in 13.2-13.3). From the repository
# root. Every game: .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0
# --replay <file>). At most 2 worker processes (RG_JOBS=2; rungames.py caps it at 2). Sealed maps and the verdict maps
# (lofoten, samso, inari) are refused by rungames.py; inari is allowed only in part i (the identity check, 13.2 O11),
# never in a scene grid. Bank maps only from the select group (loop/PROTOCOL.md:24). Replays and stderr logs go to the
# scratch folder, not to git. resume.py runs every grid (it finishes a grid stopped from outside).
E=experiments/2026-11-22-v13-local
S=${V13_KEEP:-/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v13}
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey
BANK=bank/b10_rot_30x20,bank/b12_rot_12x16,bank/b17_mx_28x28,bank/b26_my_22x22,bank/b076_rot_32x24,bank/b250_mx_27x27,bank/b283_rot_25x25
OPP=bots/v4d/c_report.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py,bots/_probe/spike_mine.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py
B=bots/v13
export RG_JOBS=2
part=${1:-all}
if [ $part = i ] || [ $part = all ]; then
  # identity (11 check 1): the base entries (every new switch off) against v12 SHIP2 (bots/v12/main.py), every opponent,
  # the combat maps, both seats; main.py = c_report.py = c_log.py (FIRST) against v4d; one switch at a time against v4d,
  # which builds no spike (V4D in bots/v4d: spike axis off), so chain.avoid, line.duel3 and ring.corners must equal
  # their base there (gate.clock differs only if the core is hit in PREP); the economy maps oresund and inari (O11: the
  # games where a scripted chain falls back to chain_bfs are counted from the report lines, script_to_bfs)
  python3 -I $E/resume.py $E/i_ident.jsonl bots/v12/main.py,$B/main_base.py,$B/c_report_base.py $OPP $COMBAT 1 > $E/i_ident.log
  python3 -I $E/resume.py $E/i_main.jsonl $B/main.py,$B/c_report.py,$B/c_log.py bots/v4d/c_report.py $COMBAT 1 > $E/i_main.log
  python3 -I $E/resume.py $E/i_one.jsonl $B/c_report_avoid.py,$B/c_report_duel3.py,$B/c_report_clock.py,$B/c_report_corners.py,$B/c_report_raid.py,$B/c_report_raidkeep.py bots/v4d/c_report.py $COMBAT 1 > $E/i_one.log
  RG_VERDICT_OK=inari python3 -I $E/resume.py $E/i_eco.jsonl bots/v12/c_report.py,$B/main_base.py,$B/c_report_base.py,$B/main.py,$B/c_report.py,$B/c_report_avoid.py,$B/c_report_duel3.py,$B/c_report_clock.py,$B/c_report_corners.py,$B/c_report_raid.py,$B/c_report_raidkeep.py bots/v4d/c_report.py oresund,inari 1 > $E/i_eco.log
  python3 -I $E/identity.py $E/i_*.jsonl > $E/i_identity.txt
fi
if [ $part = s ] || [ $part = all ]; then
  # scene games (11 check 3; mechanism checks, not an evaluation): FIRST and the base against the threat bots, v4d and
  # v12 SHIP2 on the combat maps and the bank's select maps; each switch alone and the add-ons on the combat maps
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_first.jsonl $B/c_log.py,$B/c_log_base.py $OPP,bots/v12/c_report.py $COMBAT,$BANK 1 > $E/s_first.log
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_one.jsonl $B/c_log_avoid.py,$B/c_log_duel3.py $OPP,bots/v12/c_report.py $COMBAT 1 > $E/s_one.log
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_add.jsonl $B/c_log_clock.py,$B/c_log_corners.py $OPP,bots/v12/c_report.py $COMBAT 1 > $E/s_add.log
  # the add-on of docs/selection-argument-6.md (raid.dry, raid.keep on FIRST): combat maps against every opponent, and the
  # bank's select maps against the two spike bots (the trigger needs a spike cut and no inflow)
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_raid.jsonl $B/c_log_raid.py,$B/c_log_raidkeep.py $OPP,bots/v12/c_report.py $COMBAT 1 > $E/s_raid.log
  RG_KEEP=$S/s RG_LOG=$S/s python3 -I $E/resume.py $E/s_raidbank.jsonl $B/c_log_raid.py,$B/c_log_raidkeep.py bots/_probe/spike_raider.py,bots/_probe/spike_mine.py $BANK 1 > $E/s_raidbank.log
  python3 -I $E/scene13.py $E/s_*.jsonl > $E/scene.txt
  python3 -I $E/compare13.py $E/s_*.jsonl > $E/compare.txt
fi
if [ $part = l3 ] || [ $part = all ]; then
  # layer 3 (argument 5 7: REACH with FIRST, CLOCK with FIRST + gate.clock; argument 6 7: RAID and PROTECT with FIRST +
  # raid.dry); behaviour scenes only, never results or verdicts
  python3 -I $E/layer3.py run REACH c_log.py $E/l3_reach.jsonl > $E/l3_reach.txt
  python3 -I $E/layer3.py run CLOCK c_log_clock.py $E/l3_clock.jsonl > $E/l3_clock.txt
  python3 -I $E/layer3.py run RAID c_log_raid.py $E/l3_raid.jsonl > $E/l3_raid.txt
  python3 -I $E/layer3.py run PROTECT c_log_raid.py $E/l3_protect.jsonl > $E/l3_protect.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I $E/cpu_solo.py > $E/cpu_solo.txt
  python3 -I tools/upload_lint.py bots/v13 > $E/lint.txt
fi
