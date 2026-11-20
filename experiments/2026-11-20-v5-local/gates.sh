#!/bin/sh
# Gates for v5 (v3 combat path + v4b economy path + the spike axis: c3.narrow, spike.home_clear, spike.forward).
# Run from the repository root. Every game is .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json
# (rungames.py adds --mark 0 --replay <tmp>). Parts: b, c, a, d (CPU alone: cpu_solo.py).
E=experiments/2026-11-20-v5-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
OPP=bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/spike_mine.py,bots/_probe/spike_mine_repair.py,bots/_probe/spike_mine_block.py,bots/v3/c_report.py
part=${1:-all}
if [ $part = b ] || [ $part = all ]; then
  # (b) v5 (all three) and v3 against spike_raider, the four threat bots and v3; 8 combat maps, both seats, seeds 1-2
  python3 -I $E/rungames.py $E/b_v5.jsonl --grid bots/v5/c_report.py $OPP $COMBAT 1,2 --swap > $E/b_v5.txt
  python3 -I $E/rungames.py $E/b_v3.jsonl --grid bots/v3/c_report.py $OPP $COMBAT 1,2 --swap > $E/b_v3.txt
fi
if [ $part = c ] || [ $part = all ]; then
  # (c) each switch alone (main_narrow.py, main_homeclear.py, main_forward.py) and none (main_off.py = v3 + v4b ECO)
  for k in narrow homeclear forward off; do
    python3 -I $E/rungames.py $E/c_$k.jsonl --grid bots/v5/c_report_$k.py $OPP $COMBAT 1,2 --swap > $E/c_$k.txt
  done
fi
if [ $part = a ] || [ $part = all ]; then
  # (a) health on the ten pool maps against the starter, both seats, seed 1
  python3 -I $E/rungames.py $E/a_v5.jsonl --grid bots/v5/c_report.py bots/starter $POOL 1 --swap > $E/a_v5.txt
fi
if [ $part = d ] || [ $part = all ]; then
  # (d) economy maps: v5 and v4b against v3 and v2 (deterministic opponents), both seats, seeds 1-3
  python3 -I $E/rungames.py $E/d_v5.jsonl --grid bots/v5/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/d_v5.txt
  python3 -I $E/rungames.py $E/d_v4b.jsonl --grid bots/v4b/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/d_v4b.txt
fi
