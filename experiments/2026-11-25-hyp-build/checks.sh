#!/bin/bash
# Machine checks of one bots/v15 tree (experiments/2026-11-25-hyp-build): owner rule for the named modules, upload_lint,
# the R-CPU-02 grep (no finally, bare except, except BaseException), a literal class Player in every entry file, and
# bots/v14 and earlier untouched since the base commit. Each command and its output go to <STAGE>_<check>.txt; a failed
# command prints EXIT n.   T=<tree dir holding v15> STAGE=<name> OWNERS=<mod,...> checks.sh
cd "$(dirname "$0")/../.."
E=experiments/2026-11-25-hyp-build
V=${T:?tree}/v15
run() { out=$1; shift; { echo "\$ $*"; "$@"; rc=$?; [ $rc -ne 0 ] && echo "EXIT $rc"; } > $E/$out 2>&1; }
run ${STAGE:?stage}_params_lint.txt python3 -I tools/params_lint.py $V --owners ${OWNERS:?owners}
run ${STAGE}_upload_lint.txt python3 -I tools/upload_lint.py $V
# the same without bots/v15/diag_placebo.py (another agent's diagnosis entry of a4dc908; its importlib is upload_lint's
# 2 problems, not this build's)
rm -rf $T/nodiag && mkdir -p $T/nodiag && cp -r $V $T/nodiag/v15 && rm -f $T/nodiag/v15/diag_placebo.py
run ${STAGE}_upload_lint_nodiag.txt python3 -I tools/upload_lint.py $T/nodiag/v15
run ${STAGE}_rcpu02_grep.txt sh -c "grep -nE '^\s*(finally\s*:|except\s*:|except\s+(\(.*)?BaseException)' $V/*.py; test \$? -eq 1"
run ${STAGE}_player.txt sh -c "for f in $V/main*.py $V/c_*.py $V/ref_*.py $V/diag_*.py; do grep -q '^class Player' \$f || { echo \"no class Player: \$f\"; exit 1; }; done; echo every entry file has a literal class Player"
run ${STAGE}_old_bots.txt sh -c "git diff --stat a4dc908 -- bots/v1 bots/v2 bots/v3 bots/v4a bots/v4b bots/v4c bots/v4d bots/v5 bots/v5b bots/v6 bots/v7 bots/v7a bots/v8 bots/v9 bots/v10 bots/v11 bots/v12 bots/v13 bots/v14; echo '(empty above = bots/v14 and earlier unchanged since a4dc908)'"
