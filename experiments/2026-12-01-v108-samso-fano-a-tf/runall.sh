#!/bin/bash
# v108 full test: bash runall.sh S VAR [MAPS] [SKIP1]   (S = scratch/v108 with ar/{v75,VAR,rusht,cutt,spiker,sentry})
# 1. new TF puppets (mineaware) seeds 1-6 base and var; 2. gate samso A / fano A x RUSHT CUTT mirror SPIKER SENTRY 1-6;
# 3. Clankers + old TF puppets of samso / fano seat A, seeds 1-2; 4. identity cells v RUSHT seed 1;
# 5. fresh seeds 7-12: new TF puppets, RUSHT / CUTT / mirror.  Replays are deleted.
cd "$(dirname "$0")/../.."
S=$1; V=$2; MAPS=${3:-samso fano}; SKIP1=${4:-0}; CELLS=$(for m in $MAPS; do printf "%s:A," $m; done); CELLS=${CELLS%,}; E=experiments/2026-12-01-v108-samso-fano-a-tf; R=$E/res; G=experiments/2026-11-30-gauntlet/run.py
mkdir -p $R
step() { echo "== $(date -u +%H:%M) $*"; }
step pup 1-6
[ "$SKIP1" = 1 ] || for B in ${PUPB:-v75 $V}; do
  python3 -I $G $S/ar $B $S/pn --pupdir $E/puppets --base v75 --seats A --maps $MAPS --seeds 1 2 3 4 5 6 --par 2 \
    2>&1 | tail -30; rm -rf $S/pn/rep
done
[ "$SKIP1" = 1 ] || cp $S/pn/res.jsonl $R/pup_new_s1-6_$V.jsonl
step gate 1-6
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/$V --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=base --opp spiker=$S/ar/spiker --opp sentry=$S/ar/sentry --cells $CELLS --seeds 1-6 --par 2 \
  --out $R/gate_${V}_s1-6.jsonl --scratch $S/gate 2>&1 | tail -40
step pup old
for B in v75 $V; do
  python3 -I $G $S/ar $B $S/po --base v75 --seats A --maps $MAPS --teams clankers tf --seeds 1 2 --par 2 \
    2>&1 | tail -12; rm -rf $S/po/rep
done
for B in v75 $V; do
  python3 -I $G $S/ar $B $S/p86 --pupdir experiments/2026-12-01-v86-tf-rush/puppets --base v75 --seats A \
    --maps $MAPS --seeds 1 2 --par 2 2>&1 | tail -10; rm -rf $S/p86/rep
done
cat $S/po/res.jsonl $S/p86/res.jsonl > $R/pup_old_s1-2_$V.jsonl
step ident
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/$V --opp rusht=$S/ar/rusht \
  --cells samso:B,fano:B,fano:A,senja:A,heimaey:A,andoya:A --seeds 1 --par 2 --out $R/ident_${V}.jsonl --scratch $S/gate 2>&1 | tail -15
step fresh 7-12
for B in v75 $V; do
  python3 -I $G $S/ar $B $S/pf --pupdir $E/puppets --base v75 --seats A --maps $MAPS --seeds 7 8 9 10 11 12 \
    --par 2 2>&1 | tail -30; rm -rf $S/pf/rep
done
cp $S/pf/res.jsonl $R/pup_new_s7-12_$V.jsonl
python3 -I tools/gate.py --us base=$S/ar/v75 --us var=$S/ar/$V --opp rusht=$S/ar/rusht --opp cutt=$S/ar/cutt \
  --opp mirror=base --cells $CELLS --seeds 7-12 --par 2 --out $R/gate_${V}_s7-12.jsonl --scratch $S/gate \
  2>&1 | tail -30
rm -rf $S/gate
step done
