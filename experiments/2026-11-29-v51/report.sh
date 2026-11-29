#!/bin/bash
# v51 build: one set's facts. S=<scratch> G=<set> BOT=<our name in the set> bash report.sh
#   summ.py (W/L, errors, TLE), measure.py (connected Ti r100/r200, recovery %, blackout 50+ share), cutan.py summary,
#   counts of the v51 marks in the LOG copy's stderr.
cd "$(dirname "$0")/../.."
python3 -I experiments/2026-11-29-v48/summ.py $S $G $BOT | awk '{print $1, $2, $(NF-5), $(NF-1), $NF}' | paste -sd' ' | fold -w 400
python3 -I experiments/2026-11-29-v46/measure.py $S/$G | grep -A 20 "^bot/opp" | grep -E "bot/opp|^$BOT/"
python3 -I experiments/2026-11-29-v51/cutan.py $BOT $S/$G | tail -4 | head -2
echo "marks: rewatch=$(cat $S/$G/*$BOT*.err | grep -c 'rewatch reopen') medic=$(cat $S/$G/*$BOT*.err | grep -c 'medic on') lamfix=$(cat $S/$G/*$BOT*.err | grep -c 'lam fix')"
