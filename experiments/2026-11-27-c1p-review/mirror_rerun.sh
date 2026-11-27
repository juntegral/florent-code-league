#!/bin/sh
# Re-run the eight count scripts of experiments/2026-11-27-c1p-count unchanged in a copy of the repo outside git
# (the scripts write their .json next to themselves), then compare every log and json byte for byte.
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
M=$S/rev12c/repo; D=$M/experiments/2026-11-27-c1p-count
mkdir -p $M && (cd /home/user/florent-code-league && tar --exclude=./.git -cf - .) | (cd $M && tar xf -)
mkdir -p $S/rev12c/orig && cp /home/user/florent-code-league/experiments/2026-11-27-c1p-count/* $S/rev12c/orig/
cd $M && export FLORENT_SCRATCH=$S/florent
for s in select select_sum ledger ledger_sum fidfix ringcut predict bands; do
  python3 -I $D/$s.py > $D/${s}_log.txt || echo "EXIT $? $s"
done
for f in $S/rev12c/orig/*_log.txt $S/rev12c/orig/*.json; do b=$(basename $f); cmp -s $f $D/$b && echo "SAME $b" || echo "DIFF $b"; done
