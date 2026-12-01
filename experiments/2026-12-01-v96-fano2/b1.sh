#!/bin/bash
# batch 1: puppets. clk69 seat B for the seat-B arms; pan67 seat A for RG.
R=/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65
V=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v96
cd $R
G=experiments/2026-11-30-gauntlet/run.py
P=experiments/2026-12-01-v93-fano/puppets
for arm in MBO MB1 NS RG RGB1; do
  date +%T; echo "== $arm clk69 B"
  python3 -I $G $V/up $arm $V/p_$arm --base v75old --maps fano --teams clk69 --seats B --seeds 1 2 3 4 5 6 --par ${PAR:-3} --pupdir $P 2>&1 | tail -12
done
for arm in RG; do
  date +%T; echo "== $arm pan67 A"
  python3 -I $G $V/up $arm $V/p_$arm --base v75old --maps fano --teams pan67 --seats A --seeds 1 2 3 4 5 6 --par ${PAR:-3} --pupdir $P 2>&1 | tail -12
done
date +%T; echo done
