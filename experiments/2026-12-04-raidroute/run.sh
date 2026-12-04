#!/bin/bash
# Commands behind results.md (S = this session's scratchpad; replays stay there, never committed).
set -e
S=${S:-/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad}
R=$(git rev-parse --show-toplevel)
E=$R/experiments/2026-12-04-raidroute
# A: DEF.mob conditions re-run on the server replays
python3 -I $E/mob_scenes.py $S/d148/*.r26 $S/d149/*.r26 $S/d150/*.r26 $S/d147/r145/*.r26 $S/d147/r146/*.r26 \
  $S/d147/r147/*.r26 > $E/mob_scenes.txt
# B: local check of the committed bot (62 games vs v75)
B=$S/rrB
mkdir -p $B/exp3
git archive HEAD bots/v16 | tar -x -C $B/exp3 --strip-components=2
python3 -I $R/tools/upload_lint.py $B/exp3
python3 -I $R/experiments/2026-12-02-v16/run_set.py $B/exp3 $B/out3 \
  /tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/rr/maps.txt \
  "v75=$S/opp/v75" -P 2 > $B/run3.log
grep -c "tle=[1-9]" $B/run3.log || true
grep -l "V16ERR\|Traceback" $B/out3/*.err || true
python3 -I $E/marks.py RAID.reroute $B/out3/*.r26 > $E/reroute_marks.txt
python3 -I $E/reroute_check.py $B/out3/*.r26 > $E/reroute_check.txt
# B debug: every near tie at a pick, bot key vs true board (debug copy, 6 games)
mkdir -p $B/dbg3 $B/dbgout6
git archive HEAD bots/v16 | tar -x -C $B/dbg3 --strip-components=2
python3 -I $E/dbg_patch.py $B/dbg3
# games: fano/dovre/aland as A, gotland/hallands/dovre as B, seed 1, --tle 10, replays $B/dbgout6/<map>_<seat>_v75_1.r26
python3 -I $E/tie_truth.py $B/dbgout6/*.r26 > $E/tie_truth_dbg6.txt
python3 -I $E/reroute_check.py $B/dbgout6/*.r26 >> $E/tie_truth_dbg6.txt
