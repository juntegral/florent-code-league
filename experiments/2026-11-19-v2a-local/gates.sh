#!/bin/sh
# Gate runs for v2 stage A. Run from the repository root. Every game is
# .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
E=experiments/2026-11-19-v2a-local
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey,lofoten,samso,inari
python3 -I $E/rungames.py $E/gate_a.jsonl --grid bots/v2/c_report.py bots/starter $MAPS 1 --swap > $E/gate_a.txt
python3 -I $E/rungames.py $E/gate_d.jsonl --grid bots/v2/c_report.py bots/v1/c_report.py $MAPS 1,2 --swap > $E/gate_d.txt
python3 -I $E/rungames.py $E/gate_b.jsonl --grid bots/v1/c_report.py,bots/v2/c_report.py $E/minebot.py senja,fano,heimaey,samso 1 --swap > $E/gate_b.txt
python3 -I $E/rungames.py $E/gate_c.jsonl --grid bots/v2/c_report.py bots/starter oresund,inari 1,2 --swap > $E/gate_c.txt
python3 -I $E/summarize.py > $E/gates.txt
