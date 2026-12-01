#!/bin/bash
# v115 final batch (one shell): W = scratch with up/v75 (base, v81 play), fin/v75 (v115), g_base/pup (TF puppets),
# others/ (other teams' puppets of the same cells).
#  1. TF puppets, fresh seeds 7-12, base and v115
#  2. RUSHT / CUTT / mirror seed 3, base and v115, the four cells
#  3. other teams' puppets (gauntlet run.py), seeds 1-2, base and v115
#  4. non-target maps, seed 1, base and v115 (must be the same games)
cd "$(dirname "$0")/../.."
W=$1; R=experiments/2026-12-01-v115-tf-early-eco/run115.py; P=$W/g_base/pup; G=experiments/2026-11-30-gauntlet/run.py
J=()
for c in lofoten:A lofoten:B aland:A aland:B; do
  m=${c%%:*}; s=${c#*:}
  for u in base=$W/up/v75 v115=$W/fin/v75; do
    J+=("$u:tf69=$P/tf69_${m}_$s:$m:$s:7-12")
    J+=("$u:rusht=$W/up/rusht:$m:$s:3" "$u:cutt=$W/up/cutt:$m:$s:3" "$u:mirror=$W/up/v75:$m:$s:3")
  done
done
python3 -I $R $W/final.jsonl $W/repf 2 "${J[@]}"
python3 -I $G $W/up v75 $W/o_base --base v75 --seeds 1 2 --par 2 --pupdir $W/others > $W/o_base.log 2>&1
python3 -I $G $W/fin v75 $W/o_fin --base v75 --seeds 1 2 --par 2 --pupdir $W/others > $W/o_fin.log 2>&1
J=()
for u in base=$W/up/v75 v115=$W/fin/v75; do
  J+=("$u:rusht=$W/up/rusht:hallands:A:1" "$u:cutt=$W/up/cutt:tjorn:B:1" "$u:mirror=$W/up/v75:gotland:A:1"
      "$u:rusht=$W/up/rusht:senja:B:1" "$u:cutt=$W/up/cutt:fano:A:1" "$u:mirror=$W/up/v75:heimaey:B:1")
done
python3 -I $R $W/nontarget.jsonl $W/repn 2 "${J[@]}"
echo FINAL DONE
