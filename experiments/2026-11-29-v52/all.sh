#!/bin/bash
# v52 safety set: v52 vs v50 on six maps both seats; v52 vs rusht, cutt on fano, heimaey both seats (--tle 10, 3 at a time)
# usage: all.sh OUTDIR BUILD SEED
OUT=$1; BLD=$2; SD=${3:-1}
H=$(dirname "$0")
G=()
for m in senja fano dovre hallands tjorn heimaey; do G+=("v52 v50 $m $SD" "v50 v52 $m $SD"); done
for o in rusht cutt; do for m in fano heimaey; do G+=("v52 $o $m $SD" "$o v52 $m $SD"); done; done
bash $H/../2026-11-29-v49/run3.sh $OUT $BLD "${G[@]}"
