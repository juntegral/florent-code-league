#!/bin/sh
# v9 local checks (predictions.md written first). From the repository root. Every game:
# .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
E=experiments/2026-11-20-v9-local
SCR=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v9
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
ARMS=bots/v9/c_report.py,bots/v9/c_report_local.py,bots/v9/c_report_off.py
OPP=bots/_probe/spike_raider.py,bots/_probe/spike_mine.py,bots/_probe/spike_mine_repair.py,bots/v4d/c_report.py
part=${1:-all}
if [ $part = a ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/a_health.jsonl --grid $ARMS bots/starter $POOL 1 --swap > $E/a_health.txt
fi
if [ $part = b ] || [ $part = all ]; then
  python3 -I $E/rungames.py $E/b_off.jsonl --grid bots/v9/c_report_off.py bots/v4d/c_report.py $COMBAT 1 --swap > $E/b_off.txt
  python3 -I $E/rungames.py $E/b_v4d.jsonl --grid bots/v4d/c_report.py bots/v4d/c_report.py $COMBAT 1 > $E/b_v4d.txt
  python3 -I $E/rungames.py $E/b_main.jsonl --grid bots/v9/main.py,bots/v9/c_report.py bots/v4d/c_report.py $COMBAT 1 --swap > $E/b_main.txt
fi
if [ $part = c ] || [ $part = all ]; then
  # behaviour (not a gate): each arm against the threat bots and v4d; the off arm's replays are kept for s3cond.py
  python3 -I $E/rungames.py $E/c_graph.jsonl --grid bots/v9/c_report.py $OPP $COMBAT 1,2 --swap > $E/c_graph.txt
  python3 -I $E/rungames.py $E/c_local.jsonl --grid bots/v9/c_report_local.py $OPP $COMBAT 1,2 --swap > $E/c_local.txt
  RG_KEEP=$SCR/off_replays python3 -I $E/rungames.py $E/c_off.jsonl --grid bots/v9/c_report_off.py $OPP $COMBAT 1,2 --swap > $E/c_off.txt
fi
