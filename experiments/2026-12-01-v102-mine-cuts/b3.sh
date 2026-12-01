#!/bin/bash
# v102 batch 3 (one shell, par 3): per cell, base (S/ar/v75 = this branch, server v78 hash) and its arms against RUSHT,
# CUTT, the mirror (base) and the cell's two puppets (S/pup/<slug>, mkpup102.py), one g102.py run per cell (Ti r200 / end,
# mines; replays deleted after decoding). Results S/r_<map>_<seat>.jsonl (resume: games already there are skipped).
#   bash b3.sh S SEEDS "map:seat:ARM,ARM:pup,pup" ...
cd "$(dirname "$0")/../.."
S=$1; SEEDS=$2; shift 2; E=experiments/2026-12-01-v102-mine-cuts
for c in "$@"; do
  IFS=: read -r m s arms pups <<< "$c"
  us="--us base=$S/ar/v75"; for a in ${arms//,/ }; do us="$us --us $a=$S/ar/$a"; done
  op="--opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt --opp mirror=$S/ar/v75"
  for p in ${pups//,/ }; do op="$op --opp $p=$S/pup/${p}_${m}_$s"; done
  python3 -I $E/g102.py $us $op --cells $m:$s --seeds $SEEDS --par 3 --out $S/r_${m}_$s.jsonl --scratch $S/g \
    > $S/r_${m}_$s.txt 2>&1
  echo "CELL $m $s seeds $SEEDS DONE $(date +%H:%M:%S)"
done
echo B3 DONE
