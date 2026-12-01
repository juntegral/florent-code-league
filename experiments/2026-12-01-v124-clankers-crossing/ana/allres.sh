#!/bin/bash
# Re-make every res/ text of the v124 decode. usage (repo root): bash experiments/2026-12-01-v124-clankers-crossing/ana/allres.sh S
# S = scratch with dec/ (decode.py --entities of the games in games.txt / tfgames.txt) and raiders.jsonl.
E=experiments/2026-12-01-v124-clankers-crossing
S=$1
mkdir -p $E/res
python3 -I $E/ana/raiders.py $E/games.txt $S/dec $S/raiders.jsonl 60
python3 -I $E/ana/summary.py $S/raiders.jsonl 70 > $E/res/summary.txt
python3 -I $E/ana/crossing.py $S/raiders.jsonl $S/dec 70 0.85 > $E/res/crossing_first.txt
python3 -I $E/ana/crossing.py $S/raiders.jsonl $S/dec 70 0.7 --main > $E/res/crossing_main.txt
python3 -I $E/ana/lead.py $S/raiders.jsonl $S/dec 70 > $E/res/lead.txt
: > $E/res/pergame.txt
for c in "dovre A" "tjorn B" "samso A" "fano A" "fano B" "tjorn A" "hallands A" "hallands B" "samso B"; do
  echo "== $c" >> $E/res/pergame.txt
  python3 -I $E/ana/pergame.py $S/raiders.jsonl $c 70 >> $E/res/pergame.txt
done
: > $E/res/tilepass.txt
echo "== dovre A Clankers" >> $E/res/tilepass.txt
python3 -I $E/ana/tilepass.py $E/games.txt $S/dec dovre A 70 17,8 14,5 13,5 >> $E/res/tilepass.txt
echo "== dovre A TF" >> $E/res/tilepass.txt
python3 -I $E/ana/tilepass.py $E/tfgames.txt $S/dec dovre A 70 17,8 14,5 13,5 >> $E/res/tilepass.txt
echo "== samso A Clankers" >> $E/res/tilepass.txt
python3 -I $E/ana/tilepass.py $E/games.txt $S/dec samso A 70 16,4 13,2 12,2 11,2 10,2 >> $E/res/tilepass.txt
echo "== samso A TF" >> $E/res/tilepass.txt
python3 -I $E/ana/tilepass.py $E/tfgames.txt $S/dec samso A 70 16,4 13,2 12,2 11,2 10,2 >> $E/res/tilepass.txt
echo "== tjorn B Clankers" >> $E/res/tilepass.txt
python3 -I $E/ana/tilepass.py $E/games.txt $S/dec tjorn B 70 21,3 21,6 21,9 >> $E/res/tilepass.txt
echo "== tjorn B TF" >> $E/res/tilepass.txt
python3 -I $E/ana/tilepass.py $E/tfgames.txt $S/dec tjorn B 70 21,3 21,6 21,9 >> $E/res/tilepass.txt
: > $E/res/tis.txt
for c in "dovre A" "tjorn B" "samso A" "fano A" "fano B" "tjorn A" "hallands A" "hallands B" "samso B"; do
  echo "== $c" >> $E/res/tis.txt
  python3 -I $E/ana/tis.py $E/games.txt $S/dec $c 70 >> $E/res/tis.txt
done
: > $E/res/ourmines.txt
for c in "dovre A" "tjorn B" "samso A"; do
  echo "== $c" >> $E/res/ourmines.txt
  python3 -I $E/ana/ourmines.py $E/games.txt $S/dec $c 70 >> $E/res/ourmines.txt
done
(echo "== v70+"; python3 -I $E/ana/survival.py $S/raiders.jsonl 70; echo "== v60+"; python3 -I $E/ana/survival.py $S/raiders.jsonl 60) > $E/res/survival.txt
