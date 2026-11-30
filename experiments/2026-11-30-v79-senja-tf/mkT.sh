#!/bin/bash
# mkT.sh NAME 'mode tuple' [extra senja keys]: rebuild u79 from the worktree (once with REBUILD=1), then a variant with
# antilau.tiles + antilau.mode = MODE on senja.
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
W=/home/user/florent-code-league/.claude/worktrees/agent-a7b0731c7588e45ca
cd $W
if [ -n "$REBUILD" ]; then python3 -I experiments/2026-11-29-v37/mkup.py $S/u79 --src bots/v15 | grep -E '^(v75|rusht|cutt) '; fi
K='MAPCFG["senja"] = dict(MAPCFG["senja"], **{"antilau.tiles": (((18, 3), (21, 9, "south")), ((18, 21), (21, 16, "north"))), "antilau.mode": '
python3 -I $S/mkv.py $S/u79 $1 "$K$2$3})"
