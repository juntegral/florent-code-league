#!/bin/sh
# v6 gates (predictions.md written first). From the repository root. Every game: .venv/bin/fcode run A B
# maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>). Parts: scene, c, c1, a, d.
E=experiments/2026-11-20-v6-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
OPP=bots/v4d/c_report_off.py,bots/_probe/spike_raider.py,bots/_probe/spike_mine_repair.py,bots/_probe/siege_drain.py,bots/_probe/early_sentinel.py
part=${1:-all}
# v4d is bots/v4d/c_report_off.py: bots/v4d/main.py turns the spike axis off, and so does c_report_off.py, while
# bots/v4d/c_report.py keeps the folder's config default (spike axis on, = v5b). A first run with c_report.py as v4d is
# kept in wrong_baseline/ and not used.
if [ $part = scene ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/scene_ga.jsonl --grid bots/v4d/c_report_off.py bots/_probe/siege_drain.py senja 1,2 --swap > $E/scene_ga.txt
  # (b) scene tests of plan.md change 1 on senja, seats A/B x seeds 1-2: (ga) v4d vs siege_drain (run first, separately),
  # (na) v4d vs siege_drain_clean, (da) v6 vs siege_drain
  python3 -I $E/rungames.py $E/scene_na.jsonl --grid bots/v4d/c_report_off.py bots/_probe/siege_drain_clean.py senja 1,2 --swap > $E/scene_na.txt
  python3 -I $E/rungames.py $E/scene_da.jsonl --grid bots/v6/c_report.py bots/_probe/siege_drain.py senja 1,2 --swap > $E/scene_da.txt
fi
if [ $part = c ] || [ $part = all ]; then
  # (c) v6 and v4d against v4d and the threat bots, 8 combat maps, both seats, seeds 1-2
  python3 -I $E/rungames.py $E/c_v6.jsonl --grid bots/v6/c_report.py $OPP $COMBAT 1,2 --swap > $E/c_v6.txt
  python3 -I $E/rungames.py $E/c_v4d.jsonl --grid bots/v4d/c_report_off.py $OPP $COMBAT 1,2 --swap > $E/c_v4d.txt
fi
if [ $part = c1 ] || [ $part = all ]; then
  # one switch at a time (main_budget.py, main_repair.py) and none (main_off.py = v4d)
  for k in budget repair off; do
    python3 -I $E/rungames.py $E/c_$k.jsonl --grid bots/v6/c_report_$k.py $OPP $COMBAT 1,2 --swap > $E/c_$k.txt
  done
fi
if [ $part = a ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/a_v6.jsonl --grid bots/v6/c_report.py bots/starter $POOL 1 --swap > $E/a_v6.txt
fi
if [ $part = d ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/d_v6.jsonl --grid bots/v6/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/d_v6.txt
  python3 -I $E/rungames.py $E/d_v4d.jsonl --grid bots/v4d/c_report_off.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/d_v4d.txt
fi
