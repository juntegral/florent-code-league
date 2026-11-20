#!/bin/sh
# v7 gates (predictions.md written first). From the repository root. Every game: .venv/bin/fcode run A B
# maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>). v4d = bots/v4d/c_report_off.py.
E=experiments/2026-11-20-v7-local
V4D=bots/v4d/c_report_off.py
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
OPP=$V4D,bots/_probe/spike_raider.py,bots/_probe/spike_mine_repair.py,bots/_probe/siege_drain.py,bots/_probe/early_sentinel.py,bots/_probe/core_rusher.py,bots/_probe/entrance_blocker.py
part=${1:-all}
if [ $part = scene ] || [ $part = all ]; then
  # A5 scene tests: P2-P3 (entrance_blocker, lofoten and tjorn), P4-P5 (core_rusher, dovre and senja)
  python3 -I $E/rungames.py $E/s_block.jsonl --grid $V4D,bots/v7/c_report_audit.py bots/_probe/entrance_blocker.py,bots/_probe/siege_drain_clean.py lofoten,tjorn 1,2 --swap > $E/s_block.txt
  python3 -I $E/rungames.py $E/s_rush.jsonl --grid $V4D,bots/v7/c_report_rush.py bots/_probe/core_rusher.py dovre,senja 1,2 --swap > $E/s_rush.txt
fi
if [ $part = b ] || [ $part = all ]; then
  for k in v7:bots/v7/c_report.py v4d:$V4D off:bots/v7/c_report_off.py audit:bots/v7/c_report_audit.py repair:bots/v7/c_report_repair.py rush:bots/v7/c_report_rush.py; do
    n=${k%%:*}; b=${k#*:}
    python3 -I $E/rungames.py $E/b_$n.jsonl --grid $b $OPP $COMBAT 1,2 --swap > $E/b_$n.txt
  done
fi
if [ $part = a ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/a_v7.jsonl --grid bots/v7/c_report.py bots/starter $POOL 1 --swap > $E/a_v7.txt
fi
if [ $part = c ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/c_v7.jsonl --grid bots/v7/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/c_v7.txt
  python3 -I $E/rungames.py $E/c_v4d.jsonl --grid $V4D bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/c_v4d.txt
fi
