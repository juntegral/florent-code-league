#!/bin/bash
# v95 local panel. S = scratch (S/up from mkup.py + the m95 arm folder: v75 main.py with {"mines.raid": True}).
# 1) Clankers mine puppets (14 cells, seeds 1-6) for v75 and m95; 2) RUSHT / CUTT / V75 mirror on 5 maps (jobs95.txt).
S=$1; E=experiments/2026-12-01-v95-clankers-mines; G=experiments/2026-11-30-gauntlet/run.py
for a in v75 m95; do
  python3 -I $G $S/up $a $S/pn_$a --base v75 --seeds ${SEEDS:-1 2 3 4 5 6} --par ${PAR:-4} --pupdir $E/puppets > $S/pn_$a.log 2>&1
done
PAR=${PAR:-4} python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg $E/jobs95.txt > $E/res_games.jsonl 2> $S/rg.err
echo done
