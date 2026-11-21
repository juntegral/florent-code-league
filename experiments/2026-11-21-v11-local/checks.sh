#!/bin/sh
# v11 local checks (design registered first: docs/selection-argument-2.md, commit 21612c4; section 11, amended in section 13 at 9499b76). From the repository root.
# Every game: .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <file>).
# At most 2 worker processes (rungames.py caps RG_JOBS at 2). Sealed maps are refused by rungames.py.
# Replays go to the scratch folder (V11_KEEP), not to git.
E=experiments/2026-11-21-v11-local
KEEP=${V11_KEEP:-/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v11replays}
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
# opponents: v4d and the threat probes of loop/opponents.json (kind threat_probe)
OPP=bots/v4d/c_report.py,bots/_probe/early_sentinel.py,bots/_probe/spike_mine.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py
V11=bots/v11/main_base.py,bots/v11/c_report_base.py,bots/v11/main.py,bots/v11/c_report.py,bots/v11/c_report_first4.py,bots/v11/c_report_replace.py,bots/v11/c_report_reserve2.py
part=${1:-all}
if [ $part = d ] || [ $part = all ]; then
  # diagnosis 1 (5.5 item 1) first: the senja walk with the base (and tjorn, the D5 shape)
  python3 -I $E/diag1.py > $E/diag1.txt
fi
if [ $part = a ] || [ $part = all ]; then
  # identity (check 1), safety (check 2) and scene games (check 3) in one grid: every v11 entry, the v10 comparison entry
  # (bots/v10 code, first candidate less gate.reserve) and v4d against v4d and the four threat probes, combat maps, both seats
  RG_KEEP=$KEEP python3 -I $E/rungames.py $E/a_grid.jsonl --grid bots/v4d/c_report.py,$E/v10_base_report.py,$V11 $OPP $COMBAT 1 --swap > $E/a_grid.txt
  # economy maps (section 13 / review O14, as v8's L3): StrikeCtl.on is off there, so salvo.* never runs
  # (bots/v11/strike.py:funded), spawn.safe, home.* and gate.* are off too (not eco; HomeState.on): every entry must play
  # the v10 comparison entry's game
  RG_KEEP=$KEEP python3 -I $E/rungames.py $E/a_eco.jsonl --grid $E/v10_base_report.py,bots/v11/main_base.py,bots/v11/c_report_base.py,bots/v11/main.py,bots/v11/c_report.py,bots/v11/c_report_first4.py,bots/v11/c_report_replace.py,bots/v11/c_report_reserve2.py bots/v4d/c_report.py oresund,inari 1 --swap > $E/a_eco.txt
  python3 -I $E/identity.py $E/a_grid.jsonl $E/a_eco.jsonl > $E/a_identity.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I $E/cpu_solo.py > $E/c_cpu_solo.txt
  python3 -I tools/upload_lint.py bots/v11 > $E/c_lint.txt
fi
if [ $part = s ] || [ $part = all ]; then
  python3 -I $E/scene.py $E/a_grid.jsonl $E/a_eco.jsonl > $E/scene.txt
  python3 -I $E/rise_detail.py $E/a_grid.jsonl > $E/rise_detail.txt
fi
if [ $part = p ] || [ $part = all ]; then
  # decision 1's engine probes (section 13 / review O11): spike vs barrier, spawn with the ring blocked, enemy barrier HP
  python3 -I -B rules/run_probes_d1.py > $E/probes_d1.txt
  python3 -I -B rules/run_probes.py -j 2 > $E/probes_all.txt
fi
