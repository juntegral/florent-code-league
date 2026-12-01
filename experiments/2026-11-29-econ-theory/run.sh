#!/bin/sh
# Rebuild the two result files from the repo root: sh experiments/2026-11-29-econ-theory/run.sh
D=experiments/2026-11-29-econ-theory
for s in measure econ_model; do
  { echo "\$ python3 -I $D/$s.py"; python3 -I $D/$s.py; echo "EXIT $?"; } > $D/$s.txt 2>&1
done
