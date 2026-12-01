#!/bin/sh
# Local baseline: v54 (upload-shaped folder in the scratch dir, experiments/2026-11-29-v37/mkup.py) against itself on all
# 15 rotation maps, seed 1, --tle 10.  Output json/replay in the scratch dir; local_table.py decodes them.
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad
G=$S/mapplans_local
mkdir -p $G
cd /home/user/florent-code-league
for m in senja oresund fano dovre hallands tjorn heimaey sognefjord aland andoya gotland varanger lofoten samso inari; do echo $m; done |
 xargs -P 3 -I{} sh -c ".venv/bin/fcode run $S/up/v54 $S/up/v54 maps/{}.map26 --seed 1 --tle 10 --json --replay $G/{}.replay26 > $G/{}.json 2> $G/{}.err || echo \"EXIT \$? {}\""
echo done
