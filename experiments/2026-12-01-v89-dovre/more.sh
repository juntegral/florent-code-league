#!/bin/bash
# v89: K1 on the new puppets seeds 4-6 (appends to S/pn_K1/res.jsonl), and the other-map spot check: andoya / gotland /
# hallands v RUSHT, both seats, seed 1, base v75 and K1 (S/spot.jsonl).
S=$1; E=experiments/2026-12-01-v89-dovre; G=experiments/2026-11-30-gauntlet/run.py
python3 -I $G $S/up K1 $S/pn_K1 --base v75 --maps dovre --seeds 4 5 6 --par 4 --pupdir $E/puppets > $S/pn_K1_456.log 2>&1
: > $S/jobs_spot.txt
for m in andoya gotland hallands; do for a in v75 K1; do echo "$m 1 rusht $a" >> $S/jobs_spot.txt; echo "$m 1 $a rusht" >> $S/jobs_spot.txt; done; done
mkdir -p $S/spot
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/spot $S/jobs_spot.txt > $S/spot.jsonl 2> $S/spot.err
echo more done
