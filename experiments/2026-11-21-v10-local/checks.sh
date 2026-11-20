#!/bin/sh
# v10 local checks (design registered first: docs/selection-argument-homecut.md, commit 10d9788). From the repository root.
# Every game: .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
# At most 2 worker processes (rungames.py caps RG_JOBS at 2). Sealed maps are refused by rungames.py.
E=experiments/2026-11-21-v10-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
PROBES=bots/_probe/entrance_blocker.py,bots/_probe/spike_raider.py,bots/_probe/spike_mine.py,bots/_probe/early_sentinel.py,bots/_probe/core_rusher.py,bots/_probe/siege_drain.py
part=${1:-all}
if [ $part = a ] || [ $part = all ]; then
  # identity (requirement 1): all switches off (c_report_off, main_off) and home.sense alone against v4d, both seats; the
  # v4d mirror is the reference. main.py = c_report.py (loop/mistakes.md row 10) on the same games.
  python3 -I $E/rungames.py $E/a_ident.jsonl --grid bots/v4d/c_report.py,bots/v10/c_report_off.py,bots/v10/main_off.py,bots/v10/c_report_sense.py bots/v4d/c_report.py $COMBAT 1 --swap > $E/a_ident.txt
  python3 -I $E/rungames.py $E/a_main.jsonl --grid bots/v10/main.py,bots/v10/c_report.py bots/v4d/c_report.py $COMBAT 1 --swap > $E/a_main.txt
  python3 -I $E/identity.py $E/a_ident.jsonl $E/a_main.jsonl > $E/a_identity.txt
fi
if [ $part = b ] || [ $part = all ]; then
  # safety and scene games: every v10 entry against the six threat probes and v4d on the combat maps, replays kept
  RG_KEEP=$E/replays python3 -I $E/rungames.py $E/b_scene.jsonl --grid bots/v10/c_report.py,bots/v10/c_report_all.py $PROBES,bots/v4d/c_report.py $COMBAT 1 --swap > $E/b_scene.txt
  RG_KEEP=$E/replays python3 -I $E/rungames.py $E/b_addon.jsonl --grid bots/v10/c_report_duel.py,bots/v10/c_report_ring.py,bots/v10/c_report_flow.py bots/_probe/spike_mine.py,bots/_probe/spike_raider.py,bots/_probe/entrance_blocker.py,bots/v4d/c_report.py $COMBAT 1 > $E/b_addon.txt
  # baseline for the scene counts: v4d in the same seats against the same probes (behaviour scenes are 0 by code there)
  RG_KEEP=$E/replays python3 -I $E/rungames.py $E/b_base.jsonl --grid bots/v4d/c_report.py $PROBES $COMBAT 1 --swap > $E/b_base.txt
  python3 -I $E/rungames.py $E/b_eco.jsonl --grid bots/v10/c_report.py,bots/v10/c_report_all.py bots/v4d/c_report.py oresund,inari 1 --swap > $E/b_eco.txt
fi
if [ $part = s ] || [ $part = all ]; then
  python3 -I $E/scene.py $E/scene.jsonl $E/b_scene.jsonl $E/b_addon.jsonl $E/b_base.jsonl > $E/scene.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I $E/cpu_solo.py > $E/c_cpu_solo.txt
  python3 -I tools/upload_lint.py bots/v10 > $E/c_lint.txt
fi
