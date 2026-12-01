#!/bin/bash
# v39 ablation (diagnosis, not the gate): v39log and the one-switch-back copies noretry / nocov / nolive in seat B
# against v38 (HEAD build) on fano and heimaey (the two maps where v39 lost seat B in all.sh); 3 at a time, --tle 10, seed 1.
set -u
cd "$(dirname "$0")/../.."
export S
mkdir -p $S/abl
for m in fano heimaey; do for a in v39log noretry nocov nolive; do echo "$m $a"; done; done | xargs -P 3 -L 1 bash -c 'm=$0; a=$1; n=${a}_${m}_B;
  .venv/bin/fcode run $S/head/v38 $S/up/$a maps/$m.map26 --seed 1 --tle 10 --json --replay $S/abl/$n.replay > $S/abl/$n.json 2> $S/abl/$n.err || echo "EXIT $? $n"'
echo ALLDONE
