#!/bin/bash
# batch 2: fresh seeds 7-12 for the chosen arm RGB1 and the base v75; extra puppets seeds 1-6 (tf68 A, tf70 B, clk69 A).
R=/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65
V=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v96
cd $R
G=experiments/2026-11-30-gauntlet/run.py
P=experiments/2026-12-01-v93-fano/puppets
for arm in RGB1 v75; do
  for cs in "clk69 B" "pan67 A"; do
    set -- $cs
    echo "== $arm $1 $2 7-12"; date +%T
    python3 -I $G $V/up $arm $V/p2_$arm --base v75old --maps fano --teams $1 --seats $2 --seeds 7 8 9 10 11 12 --par 3 --pupdir $P 2>&1 | grep '^|'
  done
done
for cs in "tf68 A" "tf70 B" "clk69 A"; do
  set -- $cs
  for arm in RGB1 v75; do
    echo "== $arm $1 $2 1-6"; date +%T
    python3 -I $G $V/up $arm $V/p3_$arm --base v75old --maps fano --teams $1 --seats $2 --seeds 1 2 3 4 5 6 --par 3 --pupdir $P 2>&1 | grep '^|'
  done
done
python3 -I $V/mkjobs.py 7,8,9,10,11,12 RGB1,v75 RGB1,v75 > $V/jobs_fresh.txt
PAR=3 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $V/up $V/rg2 $V/jobs_fresh.txt > $V/rg2.log 2> $V/rg2.err
echo "== fresh done"; date +%T
