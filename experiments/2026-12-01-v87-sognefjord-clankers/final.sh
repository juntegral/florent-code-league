#!/bin/bash
# v87 final code check (after run2.sh): S/u3 = mkup.py of bots/v15 with S3 written (+ lam.starve DL mark); v87 = its v75.
S=$1; E=experiments/2026-12-01-v87-sognefjord-clankers; G=experiments/2026-11-30-gauntlet/run.py
while pgrep -f run2.sh > /dev/null; do sleep 10; done
[ -d $S/u3/v87 ] || cp -r $S/u3/v75 $S/u3/v87
python3 -I $G $S/u3 v87 $S/pn_v87 --base v75 --maps sognefjord --seeds 1 2 3 4 5 6 --par 4 --pupdir $E/puppets > $S/pn_v87.log 2>&1
python3 -I $G $S/u3 v87 $S/po_v87 --base v75 --maps sognefjord --seeds 1 2 --par 4 --pupdir experiments/2026-12-01-v82-sognefjord/puppets > $S/po_v87.log 2>&1
python3 -c "
L=[]
for s in (1, 2):
    for o in ('rusht', 'cutt', 'v75'):
        L += ['sognefjord %d v87 %s' % (s, o), 'sognefjord %d %s v87' % (s, o)]
for m in ('andoya', 'tjorn', 'hallands'):
    L += ['%s 1 v87 rusht' % m, '%s 1 rusht v87' % m]
open('$E/jobs_final.txt', 'w').write('\n'.join(L) + '\n')"
mkdir -p $S/rgf
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/u3 $S/rgf $E/jobs_final.txt > $E/res_final.jsonl 2> $S/rgf.err
echo donef
