#!/bin/bash
# Argument 10 §9, §14.2 7, §17: one package arm PKG1 (base26 + P1 line.relay="act" + P5 claim.ghost="core" + MARK),
# five pinned opponents = 5 dissect tickets on readable maps. The base arm reuses the v20 holdn window (same pins fix the
# opponents' submissions; base26 plays as v20 35/35). Submit auto-activates, so 20 is reactivated at once.
cd /home/user/florent-code-league
F=.venv/bin/fcode
UP=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/up11
D=experiments/2026-11-26-arg10-send
REF=$D/refusals.log
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey
EXP=docs/selection-argument-10.md
OPP="8b5932b1-007f-483e-94e8-a2692f4b8207|EMPEROR Tung|9b439a18-02e8-438c-9299-839da5ee45cb
PANTHEON|Pantheon|9dd89083-7603-477e-a0d4-66ada447ee4e
TORSKO|Torsko|64832757-dc0d-45cc-a71e-92c8a9faf55f
COOKIE|Cookie SE|25cdb6db-ee39-491e-81a1-82f19f92d6bf
EREBUS|Erebus|0a90bb8c-8c04-44ba-867f-8ff5dceba269"
note() { echo "$(date -u +%H:%M:%S) $*" >> $REF; }
activate() {
  local v=$1 i out
  for i in $(seq 1 40); do
    out=$($F submission activate $v 2>&1)
    if echo "$out" | grep -qi "now the active\|already active"; then return 0; fi
    note "activate $v attempt $i: $(echo "$out" | tr '\n' ' ' | cut -c1-200)"
    sleep 15
  done
  return 1
}
echo "versions (window=version):" > $D/versions.txt
for W in pkg1; do
  out=$($F submit $UP/$W --name "arg10-$W" 2>&1)
  echo "$(date -u +%H:%M:%S) submit $W :: $(echo "$out" | tr '\n' ' ' | cut -c1-200)"
  V=$(echo "$out" | grep -o "Version [0-9]*" | head -1 | grep -o "[0-9]*")
  activate 20 || note "activate 20 failed after submit $W"
  if [ -z "$V" ]; then note "submit $W failed: $(echo "$out" | tr '\n' ' ' | cut -c1-300)"; echo "SUBMIT FAILED $W"; continue; fi
  echo "$W=$V" >> $D/versions.txt
  echo "$OPP" | while IFS='|' read TID NAME PIN; do
    if [ ${#TID} -lt 30 ]; then TID=$(python3 -I experiments/2026-11-25-arg8-send/team_id.py "$NAME"); fi
    while true; do
      activate $V || { note "window $W v$V could not be activated for $NAME"; $F submission activate 20 >/dev/null 2>&1; break; }
      out=$(python3 -I ops/challenge.py dissect --team-id "$TID" --team "$NAME" --match "$PIN" --maps $MAPS --expect $EXP 2>&1)
      $F submission activate 20 >/dev/null 2>&1
      line="$W v$V $NAME :: $(echo "$out" | tr '\n' ' ' | cut -c1-240)"
      echo "$(date -u +%H:%M:%S) $line"
      echo "$out" | grep -q "sent " && break
      if ! echo "$out" | grep -q "0 free slots"; then note "$line"; fi
      echo "$out" | grep -qi "refused\|error" && break
      sleep 90
    done
  done
done
activate 20
python3 -I ops/selfcheck.py
echo DONE
