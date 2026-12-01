#!/bin/sh
# usage: run.sh JOBFILE OUTDIR  (job lines: A B map seed; A/B are folder paths)
J=$1; O=$2; mkdir -p $O
F=/home/user/florent-code-league/.venv/bin/fcode; M=/home/user/florent-code-league/maps
while read a b m s; do echo "$a $b $m $s"; done < $J | xargs -P 3 -L 1 sh -c 't=$(basename $0)_$(basename $1)_$2_$3; '"$F"' run $0 $1 '"$M"'/$2.map26 --seed $3 --tle 10 --json --replay '"$O"'/$t.rep > '"$O"'/$t.json 2> '"$O"'/$t.err; e=$?; [ $e = 0 ] || echo "EXIT $e $t"'
echo done
