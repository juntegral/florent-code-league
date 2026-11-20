#!/bin/sh
# v8 local checks (predictions.md written first; no win-rate gate). From the repository root. Every game:
# .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
E=experiments/2026-11-20-v8-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
part=${1:-all}
if [ $part = a ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/a_v8.jsonl --grid bots/v8/c_report.py bots/starter $POOL 1 --swap > $E/a_v8.txt
fi
if [ $part = b ] || [ $part = all ]; then
  # off-switch identity against v4d and starter; v4d against starter twice (the starter is unseeded); main.py = c_report.py
  python3 -I $E/rungames.py $E/b_off.jsonl --grid bots/v8/c_report_off.py bots/v4d/c_report.py,bots/starter $COMBAT 1 --swap > $E/b_off.txt
  python3 -I $E/rungames.py $E/b_v4d_1.jsonl --grid bots/v4d/c_report.py bots/v4d/c_report.py,bots/starter $COMBAT 1 --swap > $E/b_v4d_1.txt
  python3 -I $E/rungames.py $E/b_v4d_2.jsonl --grid bots/v4d/c_report.py bots/starter $COMBAT 1 --swap > $E/b_v4d_2.txt
  python3 -I $E/rungames.py $E/b_main.jsonl --grid bots/v8/main.py,bots/v8/c_report.py bots/v4d/c_report.py $COMBAT 1 --swap > $E/b_main.txt
  python3 -I $E/rungames.py $E/b_eco_v8.jsonl --grid bots/v8/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/b_eco_v8.txt
  python3 -I $E/rungames.py $E/b_eco_v4d.jsonl --grid bots/v4d/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/b_eco_v4d.txt
fi
if [ $part = c ] || [ $part = all ]; then
  # behaviour timetable against starter: v8 (lean on); the v4d side is b_v4d_1 / b_v4d_2
  python3 -I $E/rungames.py $E/c_v8.jsonl --grid bots/v8/c_report.py bots/starter $COMBAT 1 --swap > $E/c_v8.txt
fi
