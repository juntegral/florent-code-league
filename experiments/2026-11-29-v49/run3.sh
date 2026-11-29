#!/bin/bash
# usage: run3.sh OUTDIR BUILD "A B map seed" ...   (at most 3 games at a time, --tle 10)
OUT=$1; BLD=$2; shift 2
F=/home/user/florent-code-league/.venv/bin/fcode; M=/home/user/florent-code-league/maps
mkdir -p $OUT
n=0
for g in "$@"; do
  set -- $g
  tag=$1-$2-$3-s$4
  ( $F run $BLD/$1 $BLD/$2 $M/$3.map26 --seed $4 --tle 10 --json --replay $OUT/$tag.replay > $OUT/$tag.json 2> $OUT/$tag.err; echo "EXIT $? $tag" >> $OUT/exit.txt ) &
  n=$((n+1))
  if [ $((n % 3)) -eq 0 ]; then wait; fi
done
wait
