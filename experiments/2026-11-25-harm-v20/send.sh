#!/bin/bash
# Harm pair for v20 (verdict-arg9 7.1): top5_holdout, --repeat 2, purpose verdict, versions 20 (active) and 19.
cd /home/user/florent-code-league
F=.venv/bin/fcode
for V in 20 19; do
  $F submission activate $V >/dev/null 2>&1
  while true; do
    out=$(python3 -I ops/challenge.py run top5_holdout --repeat 2 --purpose verdict 2>&1)
    echo "$(date -u +%H:%M:%S) v$V :: $(echo "$out" | tr '\n' ' ' | cut -c1-300)"
    echo "$out" | grep -q "0 not yet played\|nothing to send\|0 to send" && break
    echo "$out" | grep -qi "refused\|error" && break
    sleep 120
  done
done
$F submission activate 20
python3 -I ops/selfcheck.py
echo DONE
