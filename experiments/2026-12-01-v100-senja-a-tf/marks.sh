#!/bin/bash
# v100 switch check on the non-TF opponents: P4 as seat A on senja v each opponent, seed 1, replays kept in S/mk;
# then postchk.py (did the post turn on? any (18,10) mine?).   bash marks.sh S
cd "$(dirname "$0")/../.."
S=$1; F=/home/user/florent-code-league/.venv/bin/fcode; M=$PWD/maps/senja.map26; mkdir -p $S/mk
for o in rusht cutt v75 spiker sentry; do
  (cd $S/ar && $F run P4 $o $M --seed 1 --tle 10 --json --replay $S/mk/P4_$o.replay26 > $S/mk/P4_$o.json 2>&1) &
done
wait
python3 -I experiments/2026-12-01-v100-senja-a-tf/postchk.py $S/mk/P4_*.replay26
