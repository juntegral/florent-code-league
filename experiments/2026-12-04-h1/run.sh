#!/bin/bash
# H1 / H1+ / H6 local check: 62 games (31 maps x both seats, seed 1) vs v75, base HEAD 6c8dd76 and the final code
# 45f37aa (H1 7ad48d1 + H1+ 9291cda + H6 d719f77 + H1 fix 45f37aa), then the spiker check on both replay sets.
# Replays stay in the scratchpad (never committed).
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/h1
MAPS=/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/rr/maps.txt
OPP="v75=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/opp/v75"
cd /home/user/florent-code-league
git archive 6c8dd76 bots/v16 | tar -x -C $S && mv $S/bots/v16 $S/base && rmdir $S/bots
git archive 45f37aa bots/v16 | tar -x -C $S && mv $S/bots/v16 $S/fin && rmdir $S/bots
python3 -I experiments/2026-12-02-v16/run_set.py $S/base $S/out_base $MAPS "$OPP" -P 2 > $S/base.log 2>&1
python3 -I experiments/2026-12-02-v16/run_set.py $S/fin $S/out_fin $MAPS "$OPP" -P 3 > $S/fin.log 2>&1
cp $S/base.log experiments/2026-12-04-h1/base.log
cp $S/fin.log experiments/2026-12-04-h1/fin.log
python3 -I experiments/2026-12-04-h1/spiker_check.py $S/out_base > experiments/2026-12-04-h1/check_base.txt
python3 -I experiments/2026-12-04-h1/spiker_check.py $S/out_fin --marks > experiments/2026-12-04-h1/check_fin.txt
python3 -I experiments/2026-12-04-h1/ring_marks.py $S/out_fin > experiments/2026-12-04-h1/ring_fin.txt
