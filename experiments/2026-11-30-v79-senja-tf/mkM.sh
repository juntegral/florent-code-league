#!/bin/bash
# mkM.sh NAME MODE MORE_A MORE_B [EXTRA]: rebuild u79 (REBUILD=1), variant with antilau tiles + more + mode on senja.
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
W=/home/user/florent-code-league/.claude/worktrees/agent-a7b0731c7588e45ca
cd $W
if [ -n "$REBUILD" ]; then python3 -I experiments/2026-11-29-v37/mkup.py $S/u79 --src bots/v15 | grep -E '^(v75|rusht|cutt) '; fi
K='MAPCFG["senja"] = dict(MAPCFG["senja"], **{"antilau.tiles": (((18, 3), (21, 9, "south"), {"more": '$3'}), ((18, 21), (21, 16, "north"), {"more": '$4'})), "antilau.mode": '
python3 -I $S/mkv.py $S/u79 $1 "$K$2$5})"
