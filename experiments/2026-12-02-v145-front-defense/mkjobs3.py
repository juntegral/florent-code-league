import json, subprocess, sys
S = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v145"
E = "/home/user/florent-code-league/.claude/worktrees/agent-a997734486ff1c505/experiments/2026-12-02-v145-front-defense"
done = set()
for line in open(S + "/res2.jsonl"):
    d = json.loads(line)
    done.add((d["us"], d["opp"], d["map"], d["seat"], str(d["seed"])))
out = []
for line in open(S + "/jobs2.txt"):
    f = tuple(line.split())
    if f[0] != "A" and f not in done:
        out.append(f)
a2 = subprocess.run(["python3", "-I", E + "/jobs145.py", "A2", "1", "1"], capture_output=True, text=True).stdout.split("\n")
out += [tuple(l.split()) for l in a2 if l.strip()]
rr = subprocess.run(["python3", "-I", E + "/jobs145.py", "R", "1", "1"], capture_output=True, text=True).stdout.split("\n")
out += [tuple(l.split()) for l in rr if l.strip() and (" dovre B " in l or " samso B " in l)]
out.sort(key=lambda f: (f[2], f[3], f[1]))
with open(S + "/jobs3.txt", "w") as fo:
    for f in out:
        fo.write(" ".join(f) + "\n")
print(len(out))
