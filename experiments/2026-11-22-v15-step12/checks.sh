#!/bin/bash
# Machine checks of v15 steps 1-2. Each command and its output go to the named file; a failed command prints EXIT n.
cd "$(dirname "$0")/../.."
E=experiments/2026-11-22-v15-step12
run() { out=$1; shift; { echo "\$ $*"; "$@"; rc=$?; [ $rc -ne 0 ] && echo "EXIT $rc"; } > $E/$out 2>&1; }
run params_eq.txt .venv/bin/python -I $E/params_eq.py
run params_lint.txt python3 -I tools/params_lint.py bots/v15 --json $E/params_lint.json
run upload_lint.txt python3 -I tools/upload_lint.py bots/v15
run upload_lint_v14.txt python3 -I tools/upload_lint.py bots/v14
T=$(mktemp -d); cp $E/rcpu02_probe.py $T/main.py
# the fixture must FAIL with exactly the four R-CPU-02 lines (exit 1 of upload_lint is the expected result here)
run upload_lint_rcpu02_probe.txt sh -c "python3 -I tools/upload_lint.py $T > $T.out; cat $T.out; grep -c R-CPU-02 $T.out | grep -qx 4"
rm -rf $T $T.out
