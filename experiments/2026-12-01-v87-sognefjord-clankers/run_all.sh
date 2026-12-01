#!/bin/bash
# v87 local panel: S = scratch (S/up holds the arm folders from mk87.py). Puppets first, then RUSHT/CUTT/mirror/other maps.
S=$1; E=experiments/2026-12-01-v87-sognefjord-clankers; G=experiments/2026-11-30-gauntlet/run.py
for a in v75 S2 R0 S3; do
  python3 -I $G $S/up $a $S/pn_$a --base v75 --maps sognefjord --seeds 1 2 3 4 5 6 --par 4 --pupdir $E/puppets > $S/pn_$a.log 2>&1
done
for a in v75 S2 R0; do
  python3 -I $G $S/up $a $S/po_$a --base v75 --maps sognefjord --seeds 1 2 --par 4 --pupdir experiments/2026-12-01-v82-sognefjord/puppets > $S/po_$a.log 2>&1
done
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg $E/jobs.txt > $E/res_games.jsonl 2> $S/rg.err
echo done
