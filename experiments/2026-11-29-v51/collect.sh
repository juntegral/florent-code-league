#!/bin/bash
# v51 build: write safety_log.txt from the sets in S (all.sh: safe = v51 upload copy, safe50 = v50 upload copy;
# diag sets of LOG copies, see the headers). S=<scratch> bash collect.sh
cd "$(dirname "$0")/../.."
H=experiments/2026-11-29-v51
{
echo "# v51 safety set (upload copy v51 = V50 + rewatch), seed 1: S=<scratch> BOT=v51 G=safe bash $H/all.sh; summ.py; measure.py"
python3 -I experiments/2026-11-29-v48/summ.py $S safe v51
python3 -I experiments/2026-11-29-v46/measure.py $S/safe | grep -A10 "^bot/opp" | grep -E "bot/opp|^v51/"
echo
echo "# v50 reference, same set (upload copy v50; its mirror games share names, so see set base for v50 vs v50)"
python3 -I experiments/2026-11-29-v46/measure.py $S/safe50 | grep -A10 "^bot/opp" | grep -E "bot/opp|^v50/"
for d in base:v50log fv50:v51log xv51clog1:v51clog s2base:v50log xv51clog2:v51clog m5:v51log s2m5:v51log xv51dlog1:v51dlog \
         xv51dlog2:v51dlog m1:v51log; do
  echo
  echo "# set ${d%:*}, bot ${d#*:} (LOG copies via diag.sh, opponents cutt and/or v50 on the 6 maps both seats; base/s2base ="
  echo "#   v50, fv50 = V51 vs v50, xv51clog = V51's settings, m5/s2m5 = V51F, xv51dlog = V51D, m1 = V51M; seed 2: s2*, x*2)"
  python3 -I experiments/2026-11-29-v46/measure.py $S/${d%:*} | grep -E "^${d#*:}/"
  python3 -I $H/cutan.py ${d#*:} $S/${d%:*} | tail -4
done
echo "EXIT 0"
} > $H/safety_log.txt 2>&1
