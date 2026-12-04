#!/bin/bash
# Commands behind results.md (S = this session's scratchpad; replays stay there, never committed).
set -e
S=${S:-/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad}
RR=/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/rr
R=$(git rev-parse --show-toplevel)
E=$R/experiments/2026-12-04-sentdef
# 1: enemy sentinels on our core in the server replays
python3 -I $E/measure.py $S/d148/*.r26 $S/d149/*.r26 $S/d150/*.r26 $S/d152/*.r26 $S/d147/r14*/*.r26 > $E/measure.txt
# 3: local check, 62 games vs v75, per commit (sdA = 080feb0, kept; sdB = 8e5099e, reverted in 1c34298)
for x in "sdA 080feb0" "sdB 8e5099e"; do
  set -- $x
  mkdir -p $S/$1/exp
  git archive $2 bots/v16 | tar -x -C $S/$1/exp --strip-components=2
  python3 -I $R/tools/upload_lint.py $S/$1/exp
  python3 -I $R/experiments/2026-12-02-v16/run_set.py $S/$1/exp $S/$1/out $RR/maps.txt "v75=$S/opp/v75" -P 2 > $S/$1/run.log
  cp $S/$1/run.log $E/local62_$2.log
  grep -c "tle=[1-9]" $S/$1/run.log || true
  grep -l "V16ERR\|Traceback" $S/$1/out/*.err || true
  python3 -I $E/check.py $S/$1/out/*.r26 > $E/check_local_$2.txt
done
python3 -I $E/check.py $RR/E40/*.r26 | tail -2 > $E/check_base_E40.txt     # baseline replays (sE40.log), no marks
