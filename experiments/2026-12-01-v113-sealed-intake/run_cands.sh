#!/usr/bin/env bash
# Re-run every candidate tuple of docs/build-v113-sealed-intake-2026-12-01.md (one game each against an idle bot,
# seed 1, one game at a time). Writes res/cands.txt (command line + output + EXIT).
# usage: bash experiments/2026-12-01-v113-sealed-intake/run_cands.sh SCRATCH
#   SCRATCH/up0/v75 must be an mkup.py folder of the active bot (python3 -I experiments/2026-11-29-v37/mkup.py SCRATCH/up0 --src bots/v15)
set -u
E=experiments/2026-12-01-v113-sealed-intake; V=${PY:-/home/user/florent-code-league/.venv/bin/python}
S=$1; O=$(pwd)/$E/res/cands.txt; : > "$O"
run() { echo "\$ $*" >> "$O"; "$@" >> "$O" 2>&1; echo "EXIT $?" >> "$O"; echo >> "$O"; }
cd $E
T="11,10;11,9;12,11;12,8;12,13;12,6"
run $V ev113.py $S/up0/v75 $S inari A "base/in4/vn2b/vn1/vn1b/vn1c/vn2/vs2/vs2b/vs3/vs3b/vs3c/vs4/x@79:1,13:0,12;0,13;0,14;0,15;0,16;0,18/pb4@950" --rates 96 101
run $V ev113.py $S/up0/v75 $S inari B "base/in4"
run $V ev113.py $S/up0/v75 $S varanger A "base/pb4@972/pb3@900"
run $V ev113.py $S/up0/v75 $S oresund A "base/or1/or2/pb1@900/n@984:5,11:$T/n@990:5,11:$T"
cd - > /dev/null
grep -c "^EXIT [1-9]" "$O" | sed 's/^/failed commands: /' >> "$O"
