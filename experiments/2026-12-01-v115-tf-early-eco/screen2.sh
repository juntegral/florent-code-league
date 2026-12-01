#!/bin/bash
# v115 screen 2: bash screen2.sh W OUT SEEDS_PUP SEEDS_GATE CELL=VARIANT [CELL=VARIANT ...]
# CELL = loA | loB | alA | alB. Per cell: base v75 and the variant v the cell's TF puppet (SEEDS_PUP), and v RUSHT /
# CUTT / the base mirror (SEEDS_GATE), our seat only.
cd "$(dirname "$0")/../.."
W=$1; OUT=$2; SP=$3; SG=$4; shift 4
R=experiments/2026-12-01-v115-tf-early-eco/run115.py; P=$W/g_base/pup
J=()
for cv in "$@"; do
  c=${cv%%=*}; v=${cv#*=}
  case $c in loA) m=lofoten; s=A;; loB) m=lofoten; s=B;; alA) m=aland; s=A;; alB) m=aland; s=B;; esac
  for u in v75 $v; do
    J+=("$u=$W/up/$u:tf69=$P/tf69_${m}_$s:$m:$s:$SP")
    for o in rusht cutt; do J+=("$u=$W/up/$u:$o=$W/up/$o:$m:$s:$SG"); done
    J+=("$u=$W/up/$u:mirror=$W/up/v75:$m:$s:$SG")
  done
done
python3 -I $R $OUT $W/rep2 2 "${J[@]}"
echo SCREEN2 DONE
