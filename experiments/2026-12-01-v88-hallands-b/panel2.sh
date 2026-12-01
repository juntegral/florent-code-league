#!/bin/bash
# v88 seat-B panel per arm (S/up/<arm> from mk88.py): new puppets seeds 1-6, old hallands_B puppets (gauntlet + v78 new TF)
# seeds 1-6, and RUSHT / CUTT / the V75 mirror in seat A against the arm in seat B, seeds 1-6 (rungames, S/rg_<arm>.jsonl).
#   bash panel.sh S ARM ...
S=$1; shift; E=experiments/2026-12-01-v88-hallands-b; G=experiments/2026-11-30-gauntlet/run.py
SEEDS="1 2 3 4 5 6"
for a in "$@"; do
  python3 -I $G $S/up $a $S/pn6_$a --base v75 --maps hallands --seeds $SEEDS --par 4 --pupdir $E/puppets > $S/pn6_$a.log 2>&1
  python3 -I $G $S/up $a $S/po6_$a --base v75 --maps hallands --seats B --seeds $SEEDS --par 4 > $S/po6_$a.log 2>&1
  python3 -I $G $S/up $a $S/pt6_$a --base v75 --maps hallands --seats B --seeds $SEEDS --par 4 \
      --pupdir experiments/2026-11-30-v77-newtf/puppets > $S/pt6_$a.log 2>&1
  : > $S/jobs_$a.txt
  for s in $SEEDS; do for o in rusht cutt v75; do echo "hallands $s $o $a" >> $S/jobs_$a.txt; done; done
  mkdir -p $S/rg_$a
  PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg_$a $S/jobs_$a.txt > $S/rg_$a.jsonl 2> $S/rg_$a.err
  echo "$a done"
done
