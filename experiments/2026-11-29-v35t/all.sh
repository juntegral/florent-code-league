#!/bin/bash
# v35t safety set: upload copy v35t vs v34dH (the v34d entry of the base commit), LOG copy v35tlog vs v34dH (unit-turn
# timing, DL push lines), six maps x two seats (run_seq.sh), at most 3 games at a time.
#   S=<scratch v35t/ with up/ from mkup.py --src and up/v34dH from HEAD> bash all.sh ; then python3 -I summ.py $S
set -u
cd "$(dirname "$0")/../.."
export S
S=$S A=v35t B=v34dH SEED=1 bash experiments/2026-11-29-v35t/run_seq.sh
S=$S A=v35tlog B=v34dH SEED=1 bash experiments/2026-11-29-v35t/run_seq.sh
echo ALLDONE
