#!/bin/bash
# final runs: V75 identity vs RUSHT (3 maps), fidelity seeds 1-3 on the target cells
W=/home/user/florent-code-league/.claude/worktrees/agent-aa3a8bc26c20cee71
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
cd $W
python3 -I tools/gate.py --us v75orig=$S/up/v75 --us v75=$S/ar2/v75 --opp rusht=$S/ar2/rusht --cells hallands:A,tjorn:B,samso:A --seeds 1 --scratch $S/g4 --out $S/ident.jsonl > $S/ident.txt 2>&1
python3 -I tools/gate.py --us v75=$S/ar2/v75 --opp spiker=$S/ar2/spiker --cells hallands:B,sognefjord:A,sognefjord:B --seeds 1-3 --scratch $S/g2 --out $S/fid2.jsonl --by-cell > $S/fid_spiker.txt 2>&1
python3 -I tools/gate.py --us v75=$S/ar2/v75 --opp sentry=$S/ar2/sentry --cells samso:A,hallands:B,fano:A --seeds 1-3 --scratch $S/g2 --out $S/fid2.jsonl --by-cell > $S/fid_sentry.txt 2>&1
python3 -I tools/gate.py --us v75=$S/ar2/v75 --opp fasteco=$S/ar2/fasteco --cells hallands:B,samso:A --seeds 1-3 --scratch $S/g2 --out $S/fid2.jsonl --by-cell > $S/fid_fasteco.txt 2>&1
echo done > $S/final.done
