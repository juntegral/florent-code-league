#!/bin/bash
# Argument 8 section 5.4: five windows (base 15, C1 16, B1 17, A2 18, base 15 again), five pinned opponents each.
# Per ticket: activate the arm, send one dissect ticket, activate 12 at once; if no free slot, wait with 12 active.
cd /home/user/florent-code-league
F=.venv/bin/fcode
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey
EXP=docs/selection-argument-8.md
OPP="8b5932b1-007f-483e-94e8-a2692f4b8207|EMPEROR Tung|9b439a18-02e8-438c-9299-839da5ee45cb
PANTHEON|Pantheon|9dd89083-7603-477e-a0d4-66ada447ee4e
TORSKO|Torsko|64832757-dc0d-45cc-a71e-92c8a9faf55f
COOKIE|Cookie SE|25cdb6db-ee39-491e-81a1-82f19f92d6bf
EREBUS|Erebus|0a90bb8c-8c04-44ba-867f-8ff5dceba269"
for V in 15 16 17 18 15; do
  echo "$OPP" | while IFS='|' read TID NAME PIN; do
    if [ ${#TID} -lt 30 ]; then TID=$(python3 -I experiments/2026-11-25-arg8-send/team_id.py "$NAME"); fi
    while true; do
      $F submission activate $V >/dev/null 2>&1
      out=$(python3 -I ops/challenge.py dissect --team-id "$TID" --team "$NAME" --match "$PIN" --maps $MAPS --expect $EXP 2>&1)
      $F submission activate 12 >/dev/null 2>&1
      echo "$(date -u +%H:%M:%S) v$V $NAME :: $(echo "$out" | tr '\n' ' ' | cut -c1-200)"
      echo "$out" | grep -q "sent " && break
      echo "$out" | grep -q "refused" && break
      sleep 90
    done
  done
done
$F submission activate 12 2>&1 | tail -1
echo DONE
