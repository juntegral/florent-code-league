#!/bin/bash
# pupall.sh OUTTAG SEEDS BOT... : each BOT vs tf_senja_A/B puppets; one summary line per game into $S/pup_OUTTAG.jsonl
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
W=/home/user/florent-code-league/.claude/worktrees/agent-a7b0731c7588e45ca
tag=$1; seeds=$2; shift 2
cd $W
for b in "$@"; do
  python3 -I experiments/2026-11-30-gauntlet/run.py ${UP:-$S/up} $b $S/g_$tag --base ${BASE:-v75} --maps senja --teams ${TEAMS:-tf} --seats A B --seeds $seeds --par 4 > $S/g_$tag.$b.log 2>&1
done
cat $S/g_$tag/res.jsonl | python3 -c "
import sys,json
for l in sys.stdin:
    d=json.loads(l); print(d['bot'],d['cell'],d['seed'],d['winner'],d['ti_us'],d['ti_them'],d['turns'],d.get('hv_us'),d.get('hv_them'),'tb',d['our_tb'],'tle',d['our_tle'])"
