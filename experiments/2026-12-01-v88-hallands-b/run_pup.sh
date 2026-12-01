#!/bin/bash
# v88 puppet panel: S = scratch (S/up holds the arm folders from mk88.py), SEEDS e.g. "1 2", then arm names.
#   bash run_pup.sh S "1 2 3 4 5 6" v75 S3 ...    -> S/pn_<arm>/res.jsonl (new puppets), S/po_<arm>/res.jsonl (old ones, --old)
S=$1; SEEDS=$2; shift 2; E=experiments/2026-12-01-v88-hallands-b; G=experiments/2026-11-30-gauntlet/run.py
OLD=0; if [ "$1" = "--old" ]; then OLD=1; shift; fi
for a in "$@"; do
  python3 -I $G $S/up $a $S/pn_$a --base v75 --maps hallands --seeds $SEEDS --par 4 --pupdir $E/puppets > $S/pn_$a.log 2>&1
  if [ $OLD = 1 ]; then
    python3 -I $G $S/up $a $S/po_$a --base v75 --maps hallands --seats B A --seeds $SEEDS --par 4 > $S/po_$a.log 2>&1
  fi
  echo "$a $(tail -1 $S/pn_$a.log)"
done
