#!/bin/bash
# Argument 13 §9, §12, §13, §14: one bundle arm PKG4 (base26 + K1 ring.cover=mine_any + K2 line.relink=core + MARK), 10 tickets:
# the five pinned opponents twice each (same pins as the v26/v27/v28 windows), seven readable maps, 70 games.
# Seven readable maps; held-out (team, map) pairs are refused by ops/challenge.py. Submit auto-activates, so 20 is
# reactivated at once and after every ticket. The scout loop yields while this script runs.
cd /home/user/florent-code-league
F=.venv/bin/fcode
UP=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/mainchk4/up
D=experiments/2026-11-27-arg13-send
REF=$D/refusals.log
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey
EXP=docs/selection-argument-13.md
OPP="8b5932b1-007f-483e-94e8-a2692f4b8207|EMPEROR Tung|9b439a18-02e8-438c-9299-839da5ee45cb
0bf8b248-8275-47c7-a4c3-4dd62ce8e93e|Pantheon|9dd89083-7603-477e-a0d4-66ada447ee4e
bd5df261-fb0e-476e-920a-96ef88f7d441|Torsko|64832757-dc0d-45cc-a71e-92c8a9faf55f
de8e7efa-3bf8-4552-86be-b67f462b6e99|Cookie SE|25cdb6db-ee39-491e-81a1-82f19f92d6bf
9810ba35-66a9-4af3-9a2f-06651aef4109|Erebus|0a90bb8c-8c04-44ba-867f-8ff5dceba269
8b5932b1-007f-483e-94e8-a2692f4b8207|EMPEROR Tung|9b439a18-02e8-438c-9299-839da5ee45cb
0bf8b248-8275-47c7-a4c3-4dd62ce8e93e|Pantheon|9dd89083-7603-477e-a0d4-66ada447ee4e
bd5df261-fb0e-476e-920a-96ef88f7d441|Torsko|64832757-dc0d-45cc-a71e-92c8a9faf55f
de8e7efa-3bf8-4552-86be-b67f462b6e99|Cookie SE|25cdb6db-ee39-491e-81a1-82f19f92d6bf
9810ba35-66a9-4af3-9a2f-06651aef4109|Erebus|0a90bb8c-8c04-44ba-867f-8ff5dceba269"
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
W=pkg4
out=$($F submit $UP/$W --name "arg13-$W" 2>&1)
echo "$(date -u +%H:%M:%S) submit $W :: $(echo "$out" | tr '\n' ' ' | cut -c1-200)"
V=$(echo "$out" | grep -o "Version [0-9]*" | head -1 | grep -o "[0-9]*")
activate 20 || note "activate 20 failed after submit $W"
if [ -z "$V" ]; then note "submit $W failed: $(echo "$out" | tr '\n' ' ' | cut -c1-300)"; echo "SUBMIT FAILED"; exit 1; fi
echo "$W=$V" >> $D/versions.txt
echo "$OPP" | while IFS='|' read TID NAME PIN; do
  PINARG=""; [ -n "$PIN" ] && PINARG="--match $PIN"
  while true; do
    activate $V || { note "v$V could not be activated for $NAME"; $F submission activate 20 >/dev/null 2>&1; break; }
    out=$(python3 -I ops/challenge.py dissect --team-id "$TID" --team "$NAME" $PINARG --maps $MAPS --expect $EXP 2>&1)
    $F submission activate 20 >/dev/null 2>&1
    line="$W v$V $NAME :: $(echo "$out" | tr '\n' ' ' | cut -c1-240)"
    echo "$(date -u +%H:%M:%S) $line"
    echo "$out" | grep -q "sent " && break
    if ! echo "$out" | grep -q "0 free slots"; then note "$line"; fi
    echo "$out" | grep -qi "refused\|error" && break
    sleep 90
  done
done
activate 20
python3 -I ops/selfcheck.py
echo DONE
