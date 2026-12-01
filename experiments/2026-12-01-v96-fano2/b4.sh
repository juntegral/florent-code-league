#!/bin/bash
# batch 4: RGT (seat A TF tiles after a sentinel). Seat A only: puppets + RUSHT / CUTT / mirror seeds 1-6.
R=/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65
V=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v96
cd $R
G=experiments/2026-11-30-gauntlet/run.py
P=experiments/2026-12-01-v93-fano/puppets
for t in tf68 pan67 clk69; do
  echo "== RGT $t A"; date +%T
  python3 -I $G $V/up RGT $V/p5_RGT --base v75old --maps fano --teams $t --seats A --seeds 1 2 3 4 5 6 --par 3 --pupdir $P 2>&1 | grep '^| [a-z]'
done
python3 -I $V/mkjobs.py 1,2,3,4,5,6 "" RGT > $V/jobs_rgt.txt
PAR=3 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $V/up $V/rg5 $V/jobs_rgt.txt > $V/rg5.log 2> $V/rg5.err
echo "== rgt done"; date +%T
PAR=1 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $V/up $V/rg6 $V/jobs_solo.txt > $V/rg6.log 2> $V/rg6.err
echo "== solo done"; date +%T
