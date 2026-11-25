#!/bin/bash
# Local games of the A4 log fix check (experiments/2026-11-25-build-a4), through the step 4-5 runner (at most 2 games at a
# time; it refuses the sealed and verdict maps). Trees (scratch, experiments/2026-11-25-hyp-build/mkbots.py):
#   $S/before = bots/v15 at the commit before the fix (id_mark = SHIP3D+MARK, id_sen = SHIP3D+SENTINEL+MARK+REPORT,
#               id_bmark = SHIP3D+MARK+REPORT), $S/after = the fixed tree (id_mark, id_sen),
#   $S/afterdiag = the fixed tree + mkdiag.py's per-turn SFX prints (id_sen).
# id grid (identity, switch off): v4d, spike_raider, early_sentinel, siege_drain x senja, fano, dovre, hallands, tjorn,
#   heimaey x both seats, seed 1, --tle 0 (as experiments/2026-11-25-build-c1b1/run_id.sh).
# on grid (switch on): early_sentinel, siege_drain x the same six maps + bank/b10_rot_30x20, bank/b26_my_22x22 x both
#   seats, seed 1, --tle 10 (as experiments/2026-11-25-hyp-build on_a4).
# Rows to rows_<NAME>.jsonl, log to run_<NAME>.log, replays outside the repo. A failed command prints EXIT n.
#   S=<scratch> run.sh
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-a4
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
ONOPP=bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
ONMAPS=senja,fano,dovre,hallands,tjorn,heimaey,bank/b10_rot_30x20,bank/b26_my_22x22
one() {   # NAME BOT OPP MAPS TLE
  export RG_KEEP=$S/replays_$1 RG_BOTS=$S/
  rm -f $E/rows_$1.jsonl
  { echo "\$ RG_KEEP=$RG_KEEP python3 -I $R $E/rows_$1.jsonl --grid $2 $3 $4 1 --swap --tle $5"
    python3 -I $R $E/rows_$1.jsonl --grid $2 $3 $4 1 --swap --tle $5 || echo "EXIT $?"
  } > $E/run_$1.log 2>&1
  echo "done $1: $(grep -c . $E/rows_$1.jsonl) rows"
}
one idbase    $S/before/v15/id_mark.py   $IDOPP $IDMAPS 0
one idcand    $S/after/v15/id_mark.py    $IDOPP $IDMAPS 0
one on_bmark  $S/before/v15/id_bmark.py  $ONOPP $ONMAPS 10
one on_before $S/before/v15/id_sen.py    $ONOPP $ONMAPS 10
one on_after  $S/after/v15/id_sen.py     $ONOPP $ONMAPS 10
one on_diag   $S/afterdiag/v15/id_sen.py $ONOPP $ONMAPS 10
