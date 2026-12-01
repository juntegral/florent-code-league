#!/bin/bash
# v91 panel per arm (S/up/<arm>: mk91.py), SEEDS e.g. "1 2 3 4 5 6", MAPS e.g. "andoya heimaey":
#   the gauntlet puppets of MAPS, both seats (po_<arm>), the v77 new-TF puppets of MAPS (pt_<arm>), and RUSHT / CUTT /
#   the V75 mirror against the arm in both seats (rg_<arm>.jsonl; rungames lines "map seed A B").
#   bash panel91.sh S "SEEDS" "MAPS" ARM ...
S=$1; SEEDS=$2; MAPS=$3; shift 3; G=experiments/2026-11-30-gauntlet/run.py
for a in "$@"; do
  python3 -I $G $S/up $a $S/po_$a --base v75 --maps $MAPS --seats A B --seeds $SEEDS --par 4 > $S/po_$a.log 2>&1
  python3 -I $G $S/up $a $S/pt_$a --base v75 --maps $MAPS --seats A B --seeds $SEEDS --par 4 \
    --pupdir experiments/2026-11-30-v77-newtf/puppets > $S/pt_$a.log 2>&1
  : > $S/jobs_$a.txt
  for m in $MAPS; do for s in $SEEDS; do for o in rusht cutt v75; do
    echo "$m $s $o $a" >> $S/jobs_$a.txt; echo "$m $s $a $o" >> $S/jobs_$a.txt; done; done; done
  mkdir -p $S/rg_$a
  PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg_$a $S/jobs_$a.txt > $S/rg_$a.jsonl 2> $S/rg_$a.err
  echo "$a done"
done
