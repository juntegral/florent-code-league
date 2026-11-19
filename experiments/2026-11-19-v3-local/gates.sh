#!/bin/sh
# Gate runs for v3 (stage B). Run from the repository root. Every game is
# .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
E=experiments/2026-11-19-v3-local
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey,lofoten,samso,inari
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
python3 -I $E/rungames.py $E/gate_a.jsonl --grid bots/v3/c_report.py bots/starter $MAPS 1 --swap > $E/gate_a.txt
python3 -I $E/rungames.py $E/gate_d.jsonl --grid bots/v3/c_report.py bots/v2/c_report.py $MAPS 1,2 --swap > $E/gate_d.txt
python3 -I $E/rungames.py $E/gate_b.jsonl --grid bots/v3/c_report.py bots/_probe/bench.py $COMBAT 1 --swap > $E/gate_b.txt
python3 -I $E/rungames.py $E/gate_c.jsonl --grid bots/v3/c_report.py bots/_probe/early_sentinel.py,bots/_probe/spike_mine.py $COMBAT 1 --swap > $E/gate_c.txt
python3 -I $E/summarize.py > $E/gates.txt
