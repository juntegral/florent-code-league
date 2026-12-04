#!/bin/bash
# H2 + H4 (bots/v16 at 9b9f6e6) and HEAD (6c8dd76: raid.py / econ.py from git show) on the local 62-game set vs v75, run at
# the same time, -P 2 each. Replays stay in the scratchpad (never committed).
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
M=/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/rr/maps.txt
cd /home/user/florent-code-league
python3 -I experiments/2026-12-02-v16/run_set.py $S/h2h4/bot $S/h2h4/set_h $M "v75=$S/opp/v75" -P 2 > $S/h2h4/set_h2h4.log 2>&1 &
python3 -I experiments/2026-12-02-v16/run_set.py $S/h2h4/base $S/h2h4/set_base $M "v75=$S/opp/v75" -P 2 > $S/h2h4/set_base.log 2>&1 &
wait
python3 -I experiments/2026-12-04-h2h4/volt_check.py $S/h2h4/set_h $S/h2h4/set_base > experiments/2026-12-04-h2h4/volt_check.txt
