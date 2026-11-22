#!/bin/bash
# Machine checks of v15 step 3 (dec_line). Each command and its output go to the named file; a failed command prints EXIT n.
#   S=<scratch> STAGE=line checks3.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-22-v15-step3
run() { out=$1; shift; { echo "\$ $*"; "$@"; rc=$?; [ $rc -ne 0 ] && echo "EXIT $rc"; } > $E/$out 2>&1; }
run params_eq3.txt .venv/bin/python -I $E/params_eq3.py
run params_lint_${STAGE:?stage}.txt python3 -I tools/params_lint.py bots/v15 --owners dec_line,world_home --json $E/params_lint_${STAGE}.json
run upload_lint.txt python3 -I tools/upload_lint.py bots/v15
run upload_lint_v14.txt python3 -I tools/upload_lint.py bots/v14
run rcpu02_grep.txt sh -c "grep -nE '^\s*(finally\s*:|except\s*:|except\s+(\(.*)?BaseException)' bots/v15/*.py; test \$? -eq 1"
run ast_same_${STAGE}.txt python3 -I $E/ast_same.py ${S:?scratch}/bots_${STAGE}
run remaining.txt python3 -I $E/remaining.py $E/params_lint_${STAGE}.json
