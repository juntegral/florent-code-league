#!/bin/sh
# Gates for v4a (C1: oresund script, ECO path only). Run from the repository root. Every game is
# .venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json (rungames.py adds --mark 0 --replay <tmp>).
E=experiments/2026-11-20-v4a-local
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
# economy maps: v4a and v3 against starter and against v3, both seats, seeds 1-3
python3 -I $E/rungames.py $E/eco_v4a.jsonl --grid bots/v4a/c_report.py bots/starter,bots/v3/c_report.py oresund,inari 1,2,3 --swap > $E/eco_v4a.txt
python3 -I $E/rungames.py $E/eco_v3.jsonl --grid bots/v3/c_report.py bots/starter oresund,inari 1,2,3 --swap > $E/eco_v3.txt
# identity on the combat maps: v4a and v3 against the same deterministic opponents (v2, v3), both seats, seed 1.
# bots/starter is not used here: it draws unseeded random numbers, so two runs of the same game differ.
python3 -I $E/rungames.py $E/id_v4a.jsonl --grid bots/v4a/c_report.py bots/v2/c_report.py,bots/v3/c_report.py $COMBAT 1 --swap > $E/id_v4a.txt
python3 -I $E/rungames.py $E/id_v3.jsonl --grid bots/v3/c_report.py bots/v2/c_report.py,bots/v3/c_report.py $COMBAT 1 --swap > $E/id_v3.txt
# health on the combat maps against the starter too
python3 -I $E/rungames.py $E/hs_v4a.jsonl --grid bots/v4a/c_report.py bots/starter $COMBAT 1 --swap > $E/hs_v4a.txt
python3 -I $E/summarize.py > $E/gates.txt
