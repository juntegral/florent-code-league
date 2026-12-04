#!/bin/sh
# v149 health check (server unrated burst vs TF / Fable / Merch / Coreflood / jazz 2, 35 games, 18 losses).
# D = folder of downloaded replays <Opp>_<map>_<OurSeat>.r26 (not committed). Run from the repo root.
D=${1:?replay folder}
E=experiments/2026-12-04-v149health
python3 -I $E/loss.py $E/loss.jsonl $D/*.r26
python3 -I $E/table.py $E/loss.jsonl > $E/table.txt
python3 -I $E/summary.py $E/loss.jsonl > $E/summary.txt
python3 -I $E/groups.py $E/loss.jsonl > $E/groups.txt
python3 -I $E/mines.py $D/*.r26 > $E/mines.txt
python3 -I $E/acts.py $D/*.r26 > $E/acts.txt
python3 -I $E/sentinels.py $D/Fable_fano_B.r26 $D/Merch_aland_B.r26 $D/Merch_dovre_B.r26 $D/Merch_lofoten_B.r26 $D/TF_samso_A.r26 $D/jazz_hallands_B.r26 $D/Fable_dovre_B.r26 $D/Merch_tjorn_B.r26 $D/Coreflood_samso_A.r26 > $E/sentinels.txt
