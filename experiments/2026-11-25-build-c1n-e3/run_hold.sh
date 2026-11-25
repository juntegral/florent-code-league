#!/bin/bash
# The C1n on-run: rerun the 14 hold fire games of argument 8 (local reproductions: record puppet of the opponent,
# server seat and mapSeed, --tle 10; experiments/2026-11-25-build-c1b1/rungames.py) with the upload-shaped folders of
# this build (mkfolders.py): tag c1h = line.hold True (the C1 build of c1b1), tag c1n = line.hold "chain" (C1n).
# Then the two games whose C1n max exec time was high in a first run (an earlier tree of this build), alone (tag c1ncpu). A failed command prints EXIT n.
#   S=<scratch> run_hold.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-build-c1n-e3
G=experiments/2026-11-25-build-c1b1/rungames.py
{ python3 -I $G c1n $S/up/holdn_log --arm hold --jobs 2 || echo "EXIT $?"; } > $E/run_hold_c1n.log 2>&1
{ python3 -I $G c1h $S/up/hold_log --arm hold --jobs 2 || echo "EXIT $?"; } > $E/run_hold_c1h.log 2>&1
{ python3 -I $G c1ncpu $S/up/holdn_log --arm hold --jobs 1 --only 717d3fb1-3fce-4a43-8828-0e7f0cd64e2e_game_6 717d3fb1-3fce-4a43-8828-0e7f0cd64e2e_game_7 || echo "EXIT $?"; } > $E/run_hold_c1ncpu.log 2>&1
