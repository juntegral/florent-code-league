#!/bin/bash
# Regenerates the .txt outputs here. S = scratch folder holding d149/ d150/ d152/ (server replays vs TF, our seat A)
# and tfA/ (local puppet runs: out_b149, out_b150, out_bfix from experiments/2026-12-04-tfpup/run_tf.py).
S=${S:-/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad}
W=$S/tfA
cd "$(dirname "$0")"
{ for v in 149 150 152; do echo "\$ python3 -I raiderti.py 45 400 d$v/TF_*_A.r26"; python3 -I raiderti.py 45 400 $S/d$v/TF_*_A.r26; done; } > raiderti.txt
{ for m in lofoten hallands aland tjorn fano; do for v in 149 150 152; do echo "\$ python3 -I raidstat.py d$v/TF_${m}_A.r26"; python3 -I raidstat.py $S/d$v/TF_${m}_A.r26; done; done; } > raidstat.txt
{ for v in 149 150 152; do echo "\$ python3 -I spk.py 300 d$v/TF_*_A.r26"; python3 -I spk.py 300 $S/d$v/TF_*_A.r26; done; } > spk.txt
{ for m in lofoten hallands; do for v in 149 150 152; do echo "\$ python3 -I harv.py d$v/TF_${m}_A.r26 400"; python3 -I harv.py $S/d$v/TF_${m}_A.r26 400; done; done; } > harv.txt
{ for m in lofoten hallands aland; do echo "\$ python3 -I div.py d149/TF_${m}_A.r26 d150/TF_${m}_A.r26 8"; python3 -I div.py $S/d149/TF_${m}_A.r26 $S/d150/TF_${m}_A.r26 8; done; } > div.txt
{ for b in b150 bfix; do echo "\$ python3 -I mk.py ECON.zeroinc,ECON.cutonly,DEF.noheal out_$b/rep/*.replay26"; python3 -I mk.py "ECON.zeroinc,ECON.cutonly,DEF.noheal" $W/out_$b/rep/*.replay26; done; } > marks.txt
python3 -I - "$W/out_b150/rep" > zeroinc_lines.txt <<'EOF'
import os, sys
sys.argv = [sys.argv[0], "X"] + sys.argv[1:]
src = open("mk.py").read()
exec(compile(src[:src.index("tags = sys.argv")], "mk.py", "exec"))
d = sys.argv[2]
for f in sorted(os.listdir(d)):
    if "tf150" not in f:
        continue
    print("==", f)
    for r, ln in dl_lines(os.path.join(d, f), "A"):
        if "ECON.zeroinc" in ln:
            print("  ", ln)
EOF
cat $W/out_b149.txt $W/out_b150.txt $W/out_bfix.txt > puppets.txt
