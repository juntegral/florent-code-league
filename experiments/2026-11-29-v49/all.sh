#!/bin/bash
# v49 safety set: v49 vs v44 on six maps both seats; v49 vs rusht, cutt on fano, heimaey, hallands both seats (--tle 10, 3 at a time)
# usage: all.sh OUTDIR BUILD SEED
OUT=$1; BLD=$2; SD=${3:-1}
H=$(dirname "$0")
G=()
for m in senja fano dovre hallands tjorn heimaey; do G+=("v49 v44 $m $SD" "v44 v49 $m $SD"); done
for o in rusht cutt; do for m in fano heimaey hallands; do G+=("v49 $o $m $SD" "$o v49 $m $SD"); done; done
bash $H/run3.sh $OUT $BLD "${G[@]}"
