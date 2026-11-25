#!/bin/bash
# Local games of the C1n + E3 build check (experiments/2026-11-25-build-c1n-e3), through the step 4-5 runner (at most
# 2 games at a time; it refuses the sealed and verdict maps). Trees (scratch, experiments/2026-11-25-hyp-build/mkbots.py):
#   $S/base = bots/v15 at 89ad6c7 (before this build): id_mark = SHIP3D+MARK, id_bmark = SHIP3D+MARK+REPORT,
#             id_oldfold = SHIP3D+FOLD+MARK+REPORT (the fold test before this build)
#   $S/cand = this build's bots/v15: id_mark, id_fold = SHIP3D+FOLD+MARK+REPORT, id_holdn = SHIP3D+HOLDN+MARK+REPORT
# id grid (identity, switches off): v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn,
#   heimaey x both seats, seed 1, --tle 0 (as experiments/2026-11-25-build-c1b1/run_id.sh, build-a4).
# fold grid: early_sentinel (the weak opponent of the earlier fold verdict, 7/16), spike_raider, siege_drain x senja,
#   fano, dovre, hallands, tjorn, heimaey, bank/b10_rot_30x20, bank/b26_my_22x22 x both seats, seed 1, --tle 10
#   (the on_e3 grid of experiments/2026-11-25-hyp-build).
# Rows to rows_<NAME>.jsonl, log to run_<NAME>.log, replays outside the repo. A failed command prints EXIT n.
#   S=<scratch> run.sh [NAME ...]
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-c1n-e3
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
FOPP=bots/_probe/early_sentinel.py,bots/_probe/spike_raider.py,bots/_probe/siege_drain.py
FMAPS=senja,fano,dovre,hallands,tjorn,heimaey,bank/b10_rot_30x20,bank/b26_my_22x22
one() {   # NAME BOT OPP MAPS TLE
  export RG_KEEP=$S/replays_$1 RG_BOTS=$S/
  rm -f $E/rows_$1.jsonl
  { echo "\$ RG_KEEP=$RG_KEEP python3 -I $R $E/rows_$1.jsonl --grid $2 $3 $4 1 --swap --tle $5"
    python3 -I $R $E/rows_$1.jsonl --grid $2 $3 $4 1 --swap --tle $5 || echo "EXIT $?"
  } > $E/run_$1.log 2>&1
  echo "done $1: $(grep -c . $E/rows_$1.jsonl) rows"
}
for N in "${@:-idbase idcand fold_new fold_old fold_bmark}"; do
  case $N in
    idbase)     one idbase     $S/base/v15/id_mark.py    $IDOPP $IDMAPS 0 ;;
    idcand)     one idcand     $S/cand/v15/id_mark.py    $IDOPP $IDMAPS 0 ;;
    fold_new)   one fold_new   $S/cand/v15/id_fold.py    $FOPP  $FMAPS  10 ;;
    fold_old)   one fold_old   $S/base/v15/id_oldfold.py $FOPP  $FMAPS  10 ;;
    fold_bmark) one fold_bmark $S/base/v15/id_bmark.py   $FOPP  $FMAPS  10 ;;
  esac
done
