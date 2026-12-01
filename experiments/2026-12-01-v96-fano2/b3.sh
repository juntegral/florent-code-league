#!/bin/bash
# batch 3: RGS (RGB1 + nosent). Puppets; then RUSHT / CUTT / mirror both seats seeds 1-12; then other maps solo.
R=/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65
V=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v96
cd $R
G=experiments/2026-11-30-gauntlet/run.py
P=experiments/2026-12-01-v93-fano/puppets
for cs in "tf68 A 1 2 3 4 5 6" "pan67 A 1 2 3 4 5 6 7 8 9 10 11 12" "clk69 B 1 2 3 4 5 6 7 8 9 10 11 12" "tf70 B 1 2 3 4 5 6" "clk69 A 1 2 3 4 5 6"; do
  set -- $cs
  t=$1; s=$2; shift 2
  echo "== RGS $t $s"; date +%T
  python3 -I $G $V/up RGS $V/p4_RGS --base v75old --maps fano --teams $t --seats $s --seeds "$@" --par 3 --pupdir $P 2>&1 | grep '^| [a-z]'
done
python3 -I $V/mkjobs.py 1,2,3,4,5,6,7,8,9,10,11,12 RGS RGS > $V/jobs_rgs.txt
PAR=3 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $V/up $V/rg3 $V/jobs_rgs.txt > $V/rg3.log 2> $V/rg3.err
echo "== rgs done"; date +%T; uptime
# other maps, one game at a time (determinism: v75 twice on aland B vs RUSHT seed 1)
printf 'aland 1 rusht v75\naland 1 rusht v75\naland 1 rusht RGS\nsenja 1 RGS rusht\nsenja 1 v75 rusht\nheimaey 1 RGS rusht\nheimaey 1 v75 rusht\n' > $V/jobs_other.txt
PAR=1 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $V/up $V/rg4 $V/jobs_other.txt > $V/rg4.log 2> $V/rg4.err
echo "== other done"; date +%T; uptime
