#!/bin/bash
# Reproduce: S=<scratch dir>. Never commit replays; stderr and replays stay in $S/diag (outside the repo).
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-26-reopen-diag
UP=$S/diag/up
mkdir -p $UP ../srv 2>/dev/null
# 1. the upload-shaped base26 folder at HEAD (hash 2b00becd9bc6388d = the build of experiments/2026-11-26-build-r1clean/mkup.txt)
python3 -I experiments/2026-11-26-build-r1clean/mkup.py $UP
# 2. the instrumented copy = base26 + instr.diff (scratch only; bots/ is not touched)
rm -rf $UP/instr; cp -r $UP/base26 $UP/instr; (cd $UP/instr && patch -p1 -s < $OLDPWD/$E/instr.diff)
# 3. the 35 server games: plain base26 and instr, record puppet, server seat and mapSeed, --tle 10 (the method of build-r1clean/runss.py)
UP=$UP python3 -I $E/run_diag.py --jobs 2 > $E/run_diag_log.txt 2>&1
# 4. per-case timelines and the classification
python3 -I $E/diag_cases.py --print > $E/diag_cases_log.txt 2>&1
python3 -I $E/classify.py > $E/classify_log.txt 2>&1
