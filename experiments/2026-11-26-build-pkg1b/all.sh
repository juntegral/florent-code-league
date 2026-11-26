#!/bin/bash
cd /home/user/florent-code-league
E=experiments/2026-11-26-build-pkg1b
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/pkg1b
S=$S bash $E/run.sh idoff
{ echo '$ python3 -I experiments/2026-11-25-hyp-build/identity.py experiments/2026-11-26-build-r1clean/rows_idcand26.jsonl experiments/2026-11-26-build-pkg1b/rows_idoff.jsonl --base id_base26.py --cand id_pkg1off.py'; python3 -I experiments/2026-11-25-hyp-build/identity.py experiments/2026-11-26-build-r1clean/rows_idcand26.jsonl $E/rows_idoff.jsonl --base id_base26.py --cand id_pkg1off.py || echo "EXIT $?"; } > $E/identity.txt 2>&1
UPSS=$S/up python3 -I $E/runon.py --jobs 2 > $E/runon_log.txt 2>&1
UPSS=$S/up python3 -I $E/cf.py --jobs 2 > $E/cf_log.txt 2>&1
echo ALLDONE > $E/all.done
