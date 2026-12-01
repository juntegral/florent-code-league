#!/bin/bash
# v87 second panel (after run_all.sh): new puppets for S4 / S3c, old v82 puppets and RUSHT/CUTT/mirror/other maps for
# S3 / S4 / S3c. S = scratch (S/up from mk87.py).
S=$1; E=experiments/2026-12-01-v87-sognefjord-clankers; G=experiments/2026-11-30-gauntlet/run.py
while pgrep -f run_all.sh > /dev/null; do sleep 10; done
for a in S4 S3c; do
  python3 -I $G $S/up $a $S/pn_$a --base v75 --maps sognefjord --seeds 1 2 3 4 5 6 --par 4 --pupdir $E/puppets > $S/pn_$a.log 2>&1
done
for a in S3 S4 S3c; do
  python3 -I $G $S/up $a $S/po_$a --base v75 --maps sognefjord --seeds 1 2 --par 4 --pupdir experiments/2026-12-01-v82-sognefjord/puppets > $S/po_$a.log 2>&1
done
mkdir -p $S/rg2
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg2 $E/jobs2.txt > $E/res_games2.jsonl 2> $S/rg2.err
echo done2
