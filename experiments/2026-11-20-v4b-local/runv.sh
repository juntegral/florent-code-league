#!/bin/sh
cd /home/user/florent-code-league
for v in "$@"; do for seat in B A; do
 if [ $seat = B ]; then a=bots/starter; b=/tmp/claude-0/s/c1b/replaybot.py; M=0; else a=/tmp/claude-0/s/c1b/replaybot.py; b=bots/starter; M=1; fi
 SCHED=/tmp/claude-0/s/c1b/$v.json MIRROR=$M .venv/bin/fcode run $a $b maps/oresund.map26 --seed 1 --tle 10 --json --mark 0 --replay /tmp/claude-0/s/c1b/$v$seat.replay26 2>/tmp/claude-0/s/c1b/$v$seat.err >/dev/null
 python3 -c "
import sys
sys.path.insert(0, 'tools/replay')
import decode
out = decode.decode('/tmp/claude-0/s/c1b/$v$seat.replay26')
l = out['rounds'][-1]['$seat']
print('$v', '$seat', 'collected', l['titanium_collected'], 'stored', l['titanium'], 'harvesters', l['kinds'].get('harvester'), 'fails', sum(1 for x in open('/tmp/claude-0/s/c1b/$v$seat.err') if 'FAIL' in x))
"
done; done
