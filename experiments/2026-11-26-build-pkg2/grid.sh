#!/bin/bash
# check 1 of docs/build-pkg2-2026-11-26.md: the identity grid and its comparison (bash experiments/2026-11-26-build-pkg2/grid.sh)
cd /home/user/florent-code-league
E=experiments/2026-11-26-build-pkg2
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/pkg2
S=$S bash $E/run.sh idoff
{ echo '$ python3 -I experiments/2026-11-25-hyp-build/identity.py experiments/2026-11-26-build-r1clean/rows_idcand26.jsonl experiments/2026-11-26-build-pkg2/rows_idoff.jsonl --base id_base26.py --cand id_pkg2off.py'; python3 -I experiments/2026-11-25-hyp-build/identity.py experiments/2026-11-26-build-r1clean/rows_idcand26.jsonl $E/rows_idoff.jsonl --base id_base26.py --cand id_pkg2off.py || echo "EXIT $?"; } > $E/identity.txt 2>&1
echo GRIDDONE > $S/grid.done
