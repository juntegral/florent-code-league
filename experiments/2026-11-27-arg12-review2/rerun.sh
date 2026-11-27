#!/bin/sh
# arg12 second review: re-run of the mirror prediction of 12.2 (e) from the committed scripts, then compare with the committed logs.
# costfix.py writes costfix_rows.jsonl into the fix folder: the diff below must be empty for the rows too (git status shows it).
# Usage: sh experiments/2026-11-27-arg12-review2/rerun.sh <replay dir of the count sample P> > experiments/2026-11-27-arg12-review2/rerun_log.txt
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${TMPDIR:-/tmp}/arg12r2
mkdir -p "$OUT"
FLORENT_SCRATCH="$1" python3 -I "$ROOT/experiments/2026-11-27-arg12-fix/costfix.py" > "$OUT/costfix.txt"
python3 -I "$ROOT/experiments/2026-11-27-arg12-fix/predict.py" > "$OUT/predict.txt"
diff "$OUT/costfix.txt" "$ROOT/experiments/2026-11-27-arg12-fix/costfix_log.txt" && echo "costfix_log.txt: identical"
diff "$OUT/predict.txt" "$ROOT/experiments/2026-11-27-arg12-fix/predict_log.txt" && echo "predict_log.txt: identical"
grep -E "^(ALL|Cookie|EMPEROR|Erebus|Pantheon|Torsko)" "$OUT/predict.txt"
