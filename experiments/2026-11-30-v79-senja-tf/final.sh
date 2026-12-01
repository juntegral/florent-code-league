#!/bin/bash
# final.sh: build v79 / v79log from the worktree into $S/up, run the safety jobs (senja with the log copy; six other maps
# v RUSHT for v79 and v75), then the puppets (tf, clankers senja cells; the v78 new TF senja puppets).
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
W=/home/user/florent-code-league/.claude/worktrees/agent-a7b0731c7588e45ca
cd $W
python3 -I experiments/2026-11-29-v37/mkup.py $S/u79 --src bots/v15 | grep -E '^v75 '
rm -rf $S/up/v79 $S/up/v79log
cp -r $S/u79/v75 $S/up/v79
cp -r $S/u79/v75 $S/up/v79log
sed -i 's/(V75, MARK)/(V75, MARK, LOG)/' $S/up/v79log/main.py
grep -c LOG $S/up/v79log/main.py
python3 -I $S/jobs.py senja 1,2 v75,rusht,cutt v79log > $S/jobs_fin.txt
python3 -I $S/jobs.py aland,gotland,hallands,samso,fano,heimaey 1 rusht v79 v75 >> $S/jobs_fin.txt
wc -l < $S/jobs_fin.txt
mkdir -p $S/repfin
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/repfin $S/jobs_fin.txt > $S/res_fin.jsonl 2>&1
python3 -I experiments/2026-11-30-v78-cells/agg.py $S/res_fin.jsonl v79log v79 v75
rm -rf $S/g_fin $S/g_fin2
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up v79 $S/g_fin --base v75 --maps senja --seats A B --seeds 1 2 --par 4 > $S/g_fin.log 2>&1
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up v79 $S/g_fin2 --base v75 --maps senja --teams tf --seats A B --seeds 1 2 --par 4 --pupdir experiments/2026-11-30-v78-cells/puppets > $S/g_fin2.log 2>&1
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up v75 $S/g_fin3 --base v75 --maps senja --teams tf --seats A B --seeds 1 2 --par 4 --pupdir experiments/2026-11-30-v78-cells/puppets > $S/g_fin3.log 2>&1
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up v75 $S/g_fin4 --base v75 --maps senja --teams clankers --seats A B --seeds 1 2 --par 4 > $S/g_fin4.log 2>&1
for g in g_fin g_fin2 g_fin3 g_fin4; do
  cat $S/$g/res.jsonl | python3 -c "
import sys,json
for l in sys.stdin:
    d=json.loads(l); print('$g',d['bot'],d['cell'],d['seed'],d['winner'],d['ti_us'],d['ti_them'],d['turns'],'tb',d['our_tb'],'tle',d['our_tle'],'pe',d['pup_err'])"
done
