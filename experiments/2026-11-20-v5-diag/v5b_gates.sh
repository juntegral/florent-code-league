#!/bin/sh
# v5b gates for the predictions in v5b_predictions.md (written before this ran). From the repository root.
E=experiments/2026-11-20-v5-diag
COMBAT=senja,fano,dovre,hallands,tjorn,heimaey,lofoten,samso
OPP=bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/spike_mine.py,bots/_probe/spike_mine_repair.py,bots/_probe/spike_mine_block.py,bots/v3/c_report.py
CN=$(python3 -c "import json; print(','.join(json.load(open('loop/declarations/005.json'))['stages']['confirm_new']['maps']))")
# P1: economy maps without a plan, against v3 and the v3 mirror
python3 -I $E/rungames.py $E/p1_v5b.jsonl --grid bots/v5b/c_report.py bots/v3/c_report.py bank/b172_mx_36x36_isl,bank/b313_mx_20x30_isl,bank/b123_rot_30x24_isl 2008,2009 --swap > $E/p1_v5b.txt
python3 -I $E/rungames.py $E/p1_v3.jsonl --grid bots/v3/c_report.py bots/v3/c_report.py bank/b172_mx_36x36_isl,bank/b313_mx_20x30_isl,bank/b123_rot_30x24_isl 2008,2009 > $E/p1_v3.txt
# P2: planned economy maps against v4b
python3 -I $E/rungames.py $E/p2_v5b.jsonl --grid bots/v5b/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/p2_v5b.txt
python3 -I $E/rungames.py $E/p2_v4b.jsonl --grid bots/v4b/c_report.py bots/v3/c_report.py,bots/v2/c_report.py oresund,inari 1,2,3 --swap > $E/p2_v4b.txt
# P3, P5: the 192 combat games of experiments/2026-11-20-v5-local (b), with v5b in v5's place
python3 -I $E/rungames.py $E/p3_v5b.jsonl --grid bots/v5b/c_report.py $OPP $COMBAT 1,2 --swap > $E/p3_v5b.txt
# P4: loop iteration 005's confirm_new units (v3 opponent, both seats)
python3 -I $E/rungames.py $E/p4_v5b.jsonl --grid bots/v5b/c_report.py bots/v3/c_report.py $CN 2008,2009 --swap > $E/p4_v5b.txt
