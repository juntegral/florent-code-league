#!/bin/sh
# Gates for v4c (C6 + C3, WAR path only). Run from the repository root. Every game is
# .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
# Part names: b (threat bots and v3), a (health), c (economy maps unchanged from v4b). CPU alone: cpu_solo.sh.
E=experiments/2026-11-20-v4c-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
POOL=$COMBAT,oresund,inari
OPP=bots/_probe/early_sentinel.py,bots/_probe/spike_mine.py,bots/_probe/spike_mine_repair.py,bots/_probe/spike_mine_block.py,bots/v3/c_report.py
part=${1:-all}
if [ $part = b ] || [ $part = all ]; then
  # (b) v4c and v3 against the four threat bots and v3, 8 combat maps, both seats, seeds 1-2
  python3 -I $E/rungames.py $E/b_v4c.jsonl --grid bots/v4c/c_report.py $OPP $COMBAT 1,2 --swap > $E/b_v4c.txt
  python3 -I $E/rungames.py $E/b_v3.jsonl --grid bots/v3/c_report.py $OPP $COMBAT 1,2 --swap > $E/b_v3.txt
fi
if [ $part = b1 ]; then
  # the same with one change at a time (config switches c6.on / c3.on)
  python3 -I $E/rungames.py $E/b_c6only.jsonl --grid bots/v4c/c_report_c6only.py $OPP $COMBAT 1,2 --swap > $E/b_c6only.txt
  python3 -I $E/rungames.py $E/b_c3only.jsonl --grid bots/v4c/c_report_c3only.py $OPP $COMBAT 1,2 --swap > $E/b_c3only.txt
fi
if [ $part = a ] || [ $part = all ]; then
  # (a) health on the 10 pool maps against the starter, both seats, seed 1
  python3 -I $E/rungames.py $E/a_v4c.jsonl --grid bots/v4c/c_report.py bots/starter $POOL 1 --swap > $E/a_v4c.txt
fi
if [ $part = c ] || [ $part = all ]; then
  # (c) economy maps: v4c and v4b against the starter, v3 and v2, both seats, seeds 1-3. Identity is judged against the
  # deterministic opponents (v3, v2); the starter draws unseeded random numbers (its games are listed, not compared)
  python3 -I $E/rungames.py $E/c_v4c.jsonl --grid bots/v4c/c_report.py bots/starter,bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/c_v4c.txt
  python3 -I $E/rungames.py $E/c_v4b.jsonl --grid bots/v4b/c_report.py bots/starter,bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/c_v4b.txt
fi
