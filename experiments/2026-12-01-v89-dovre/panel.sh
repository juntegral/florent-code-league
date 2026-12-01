#!/bin/bash
# v89 dovre panel per arm (S/up/<arm> from mk89.py), SEEDS e.g. "1 2 3 4 5 6":
#   new seat-B puppets (pn_<arm>), the gauntlet's dovre puppets both seats (po_<arm>), and RUSHT / CUTT / the V75 mirror
#   against the arm in both seats (rg_<arm>.jsonl, rungames: "dovre seed A B").
#   bash panel.sh S "SEEDS" ARM ...
S=$1; SEEDS=$2; shift 2; E=experiments/2026-12-01-v89-dovre; G=experiments/2026-11-30-gauntlet/run.py
for a in "$@"; do
  python3 -I $G $S/up $a $S/pn_$a --base v75 --maps dovre --seeds $SEEDS --par 4 --pupdir $E/puppets > $S/pn_$a.log 2>&1
  python3 -I $G $S/up $a $S/po_$a --base v75 --maps dovre --seats A B --seeds $SEEDS --par 4 > $S/po_$a.log 2>&1
  : > $S/jobs_$a.txt
  for s in $SEEDS; do for o in rusht cutt v75; do echo "dovre $s $o $a" >> $S/jobs_$a.txt; echo "dovre $s $a $o" >> $S/jobs_$a.txt; done; done
  mkdir -p $S/rg_$a
  PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg_$a $S/jobs_$a.txt > $S/rg_$a.jsonl 2> $S/rg_$a.err
  echo "$a done"
done
