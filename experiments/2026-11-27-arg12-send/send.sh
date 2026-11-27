#!/bin/bash
# Argument 12 §9, §12.12, §14: one bundle arm PKG3 (base26 + C1 raid.off + C2 raid.pass + C3 nav.launcher + MARK), 10 tickets:
# the five pinned opponents (same pins as the v26/v27 windows) + the five top-10 teams that are not pinned, by rank on
# loop/ladder/20261127T182151Z-ladder.json (Merch Trader, TF, O(1), The Flotte Experience, AlphaDuck; latest submission).
# Seven readable maps; held-out (team, map) pairs are refused by ops/challenge.py. Submit auto-activates, so 20 is
# reactivated at once and after every ticket. The scout loop yields while this script runs.
cd /home/user/florent-code-league
F=.venv/bin/fcode
UP=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/mainchk/up
D=experiments/2026-11-27-arg12-send
REF=$D/refusals.log
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey
EXP=docs/selection-argument-12.md
OPP="8b5932b1-007f-483e-94e8-a2692f4b8207|EMPEROR Tung|9b439a18-02e8-438c-9299-839da5ee45cb
0bf8b248-8275-47c7-a4c3-4dd62ce8e93e|Pantheon|9dd89083-7603-477e-a0d4-66ada447ee4e
bd5df261-fb0e-476e-920a-96ef88f7d441|Torsko|64832757-dc0d-45cc-a71e-92c8a9faf55f
de8e7efa-3bf8-4552-86be-b67f462b6e99|Cookie SE|25cdb6db-ee39-491e-81a1-82f19f92d6bf
9810ba35-66a9-4af3-9a2f-06651aef4109|Erebus|0a90bb8c-8c04-44ba-867f-8ff5dceba269
4691bd56-45c2-460c-a5a5-eb7563c594cb|Merch Trader|
383aecea-aeb7-4b81-9296-40ffb22eecf6|TF|
7419695b-3b8f-4a50-8cce-e545b086c670|O(1)|
78b72cb2-22c7-4e17-bd36-2883eb5a8524|The Flotte Experience|
3a7b78b8-5d79-4e55-94a3-7732fcaa4105|AlphaDuck|"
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
W=pkg3
out=$($F submit $UP/$W --name "arg12-$W" 2>&1)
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
