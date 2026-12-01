#!/bin/bash
# v97 puppet runs: bash pup.sh S PAR "SEEDS" "MAPS" ARM [ARM ...]  -> S/p_<arm>/res.jsonl (resumable), S/p_<arm>.log
# (gauntlet run.py with experiments/2026-12-01-v97-aland-senja/puppets; base v75 = S/ar/v75)
cd "$(dirname "$0")/../.."
S=$1; PAR=$2; SEEDS=$3; MAPS=$4; shift 4
for a in "$@"; do
  python3 -I experiments/2026-11-30-gauntlet/run.py $S/ar $a $S/p_$a --base v75 --maps $MAPS --seats A B --seeds $SEEDS \
    --par $PAR --pupdir experiments/2026-12-01-v97-aland-senja/puppets > $S/p_$a.log 2>&1 &
done
wait
