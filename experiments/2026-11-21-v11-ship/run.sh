#!/bin/bash
# safety and identity-in-spirit check of the v11 upload entry (bots/v11/c_report.py = SHIP) vs v4d and threat probes
cd /home/user/florent-code-league
S=$1
run() { a=$1; b=$2; m=$3; out=$S/$(basename $(dirname $a))_$(basename $a .py)__$(basename $(dirname $b))_$(basename $b .py)__${m}.json
  .venv/bin/fcode run $a $b maps/$m.map26 --seed 1 --tle 10 --json > $out 2>$out.err; echo "EXIT $? $a $b $m"; }
export -f run; export S
for m in senja fano dovre hallands tjorn heimaey lofoten samso oresund; do
  echo "bots/v11/c_report.py bots/v4d/c_report.py $m"; echo "bots/v4d/c_report.py bots/v11/c_report.py $m"
done > $S/jobs.txt
for b in bots/_probe/spike_raider.py bots/_probe/entrance_blocker.py; do for m in fano hallands; do echo "bots/v11/c_report.py $b $m"; done; done >> $S/jobs.txt
xargs -P 2 -L 1 bash -c 'run "$0" "$1" "$2"' < $S/jobs.txt
