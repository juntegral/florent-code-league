"""Copy bots/v15 to scratch/v15_nov88 with the v88 hallands MAPCFG block removed (the gate example's base)."""
import os, shutil
SRC = "/home/user/florent-code-league/.claude/worktrees/agent-aa3a8bc26c20cee71/bots/v15"
DST = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v15_nov88"
shutil.rmtree(DST, ignore_errors=True)
shutil.copytree(SRC, DST)
p = os.path.join(DST, "mapcfg.py")
lines = open(p).read().split("\n")
i = [k for k, l in enumerate(lines) if l.startswith("# v88 arm K")][0]
j = [k for k, l in enumerate(lines) if k > i and l.startswith('MAPCFG["hallands"] = dict(MAPCFG["hallands"]')][0]
print("removed lines", i + 1, "-", j + 1)
del lines[i:j + 1]
open(p, "w").write("\n".join(lines))
