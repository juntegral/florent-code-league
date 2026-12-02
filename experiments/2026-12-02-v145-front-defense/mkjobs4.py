import subprocess
S = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v145"
E = "/home/user/florent-code-league/.claude/worktrees/agent-a997734486ff1c505/experiments/2026-12-02-v145-front-defense"
CELLS = {("dovre", "B"), ("samso", "B"), ("sognefjord", "A"), ("lofoten", "A"), ("hallands", "A"), ("hallands", "B")}
out = []
for arms, seed in (("F", "1"), ("base,F", "2")):
    txt = subprocess.run(["python3", "-I", E + "/jobs145.py", arms, seed, seed], capture_output=True, text=True).stdout
    for l in txt.split("\n"):
        f = l.split()
        if len(f) == 5 and (f[2], f[3]) in CELLS:
            out.append(l)
for l in ("F pup:tf90a_tjorn_A tjorn A 1", "F pup:tfr_tjorn_B tjorn B 1", "F pup:clk78_dovre_A dovre A 1",
          "F pup:tf90a_fano_A fano A 1", "F pup:tf85b_sognefjord_B sognefjord B 1", "F cutt aland A 1",
          "F rusht gotland A 1"):
    out.append(l)
open(S + "/jobs4.txt", "w").write("\n".join(out) + "\n")
print(len(out))
