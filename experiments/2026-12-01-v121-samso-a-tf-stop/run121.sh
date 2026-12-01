#!/bin/bash
# v121 full test: bash run121.sh W ARM...   (W = scratch with ar/{v121b,ARM...,rusht,cutt,spiker,sentry} and ar0_v75pre =
# the bots/v15 build before this change). Two games at a time; replays deleted. Results in res/.
# 1. TF puppets (v121 dir: tf84 / tf88 / tf78s / tf78bs, spike- and mine-aware) seeds 1-6, base and arms
# 2. old puppets: v108 tf78 / tf78b (mineaware now passed, run.py v121) seeds 1-6; gauntlet clankers / tf samso A and v86
#    tfn / tfm seeds 1-2
# 3. gate samso A x RUSHT CUTT mirror SPIKER SENTRY seeds 1-6 per arm
# 4. identity: the pre-change build vs v121b (no arm) on the ring / intercept cells and samso, v RUSHT seed 1; each arm
#    vs v121b on samso B, fano A
# 5. fresh seeds 7-12: v121 puppets; gate RUSHT CUTT mirror
cd "$(dirname "$0")/../.."
W=$1; shift; ARMS="$*"; E=experiments/2026-12-01-v121-samso-a-tf-stop; R=$E/res; G=experiments/2026-11-30-gauntlet/run.py
mkdir -p $R
step() { echo "== $(date -u +%H:%M) $*"; }
step pup 1-6
for B in v121b $ARMS; do
  python3 -I $G $W/ar $B $W/p1 --pupdir $E/puppets --base v75 --seats A --maps samso --seeds 1 2 3 4 5 6 --par 2 2>&1 | grep "^| tf" | sed "s/^/$B /"
  rm -rf $W/p1/rep
done
cp $W/p1/res.jsonl $R/pup121_s1-6.jsonl
step pup old
for B in v121b $ARMS; do
  python3 -I $G $W/ar $B $W/p2 --pupdir experiments/2026-12-01-v108-samso-fano-a-tf/puppets --base v75 --seats A --maps samso --seeds 1 2 3 4 5 6 --par 2 2>&1 | grep "^| tf" | sed "s/^/$B /"
  python3 -I $G $W/ar $B $W/p2 --base v75 --seats A --maps samso --teams clankers tf --seeds 1 2 --par 2 2>&1 | grep "^| [ct]" | sed "s/^/$B /"
  python3 -I $G $W/ar $B $W/p2 --pupdir experiments/2026-12-01-v86-tf-rush/puppets --base v75 --seats A --maps samso --seeds 1 2 --par 2 2>&1 | grep "^| t" | sed "s/^/$B /"
  rm -rf $W/p2/rep
done
cp $W/p2/res.jsonl $R/pup_old_s1-6.jsonl
step gate 1-6
for V in $ARMS; do
  python3 -I tools/gate.py --us base=$W/ar/v121b --us var=$W/ar/$V --opp rusht=$W/ar/rusht --opp cutt=$W/ar/cutt \
    --opp mirror=base --opp spiker=$W/ar/spiker --opp sentry=$W/ar/sentry --cells samso:A --seeds 1-6 --par 2 \
    --out $R/gate_${V}_s1-6.jsonl --scratch $W/gate 2>&1 | grep -A16 "== matrix"
done
step ident
python3 -I tools/gate.py --us base=$W/ar0_v75pre --us var=$W/ar/v121b --opp rusht=$W/ar/rusht \
  --cells heimaey:A,hallands:B,andoya:A,aland:A,tjorn:A,samso:A,samso:B,fano:A --seeds 1 --par 2 --out $R/ident_code.jsonl \
  --scratch $W/gate 2>&1 | grep -E "pairs=|errors"
for V in $ARMS; do
  python3 -I tools/gate.py --us base=$W/ar/v121b --us var=$W/ar/$V --opp rusht=$W/ar/rusht --cells samso:B,fano:A \
    --seeds 1 --par 2 --out $R/ident_${V}.jsonl --scratch $W/gate 2>&1 | grep -E "pairs=|errors"
done
step fresh 7-12
for B in v121b $ARMS; do
  python3 -I $G $W/ar $B $W/p3 --pupdir $E/puppets --base v75 --seats A --maps samso --seeds 7 8 9 10 11 12 --par 2 2>&1 | grep "^| tf" | sed "s/^/$B /"
  rm -rf $W/p3/rep
done
cp $W/p3/res.jsonl $R/pup121_s7-12.jsonl
for V in $ARMS; do
  python3 -I tools/gate.py --us base=$W/ar/v121b --us var=$W/ar/$V --opp rusht=$W/ar/rusht --opp cutt=$W/ar/cutt \
    --opp mirror=base --cells samso:A --seeds 7-12 --par 2 --out $R/gate_${V}_s7-12.jsonl --scratch $W/gate 2>&1 \
    | grep -A12 "== matrix"
done
rm -rf $W/gate
step DONE
