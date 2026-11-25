#!/bin/bash
# Machine checks of one committed tree of v15 steps 4-5 / seeding. The tree is unpacked from git (REV) into the scratch
# folder so the check sees exactly the commit. Each command and its output go to the named file; a failed command
# prints EXIT n.   S=<scratch> STAGE=<name> REV=<commit> OWNERS=<mod,...> checks45.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-v15-step45
T=${S:?scratch}/tree_${STAGE:?stage}
rm -rf $T && mkdir -p $T && git archive ${REV:?rev} bots/v15 bots/v14 | tar -x -C $T
run() { out=$1; shift; { echo "\$ $*"; "$@"; rc=$?; [ $rc -ne 0 ] && echo "EXIT $rc"; } > $E/$out 2>&1; }
run params_lint_${STAGE}.txt python3 -I tools/params_lint.py $T/bots/v15 --owners ${OWNERS:?owners} --json $E/params_lint_${STAGE}.json
run upload_lint_${STAGE}.txt python3 -I tools/upload_lint.py $T/bots/v15
run rcpu02_grep_${STAGE}.txt sh -c "grep -nE '^\s*(finally\s*:|except\s*:|except\s+(\(.*)?BaseException)' $T/bots/v15/*.py; test \$? -eq 1"
run player_${STAGE}.txt sh -c "for f in $T/bots/v15/main*.py $T/bots/v15/c_*.py $T/bots/v15/ref_*.py; do grep -q '^class Player' \$f || { echo \"no class Player: \$f\"; exit 1; }; done; echo every entry file has a literal class Player"
run v14_same_${STAGE}.txt sh -c "git diff --stat c285dd5 $REV -- bots/v14 bots/v4d bots/_probe; git log --format=%h -1 -- bots/v14; for f in bots/v14/*.py; do cmp -s \$f $S/v15s12/bots/v14/\$(basename \$f) || { echo DIFF \$f; exit 1; }; done; echo bots/v14 byte-equal to the copy of the step 1-2 v14 games"
run tree_${STAGE}.txt sh -c "cd $T/bots/v15 && sha256sum *.py | sha256sum; cd $S/v15s45/bots_${STAGE}/v15 2>/dev/null && for f in $T/bots/v15/*.py; do cmp -s \$f \$(basename \$f) || echo DIFF \$(basename \$f); done; echo compared with the scratch copy the games ran"
