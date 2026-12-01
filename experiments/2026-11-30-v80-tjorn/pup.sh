#!/bin/bash
# usage: pup.sh SEATS SEEDS BOT...   (puppet cells on tjorn)
cd /home/user/florent-code-league/.claude/worktrees/agent-ae59fa4a750a8bd09
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/tj
E=experiments/2026-11-30-v80-tjorn
seats=$1; seeds=$2; shift 2
for b in "$@"; do
  python3 -I experiments/2026-11-30-gauntlet/run.py $S/up $b $S/g_$b --base v75 --maps tjorn --seats $seats --seeds $seeds --par 4 --pupdir $E/puppets > $S/pup_${b}_$seats.txt 2>&1
done
