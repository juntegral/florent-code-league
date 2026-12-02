import glob
import sys
sys.path.insert(0, "/home/user/florent-code-league/.claude/worktrees/agent-a4c4820a91924c6d7/tools/replay")
import decode as D
for rep in sorted(glob.glob(sys.argv[1])):
    seat = rep.split("_")[-2]
    d = D.decode(rep, with_entities=False)
    m = [(e[0], e[5][e[5].index("DL pocket.spike"):][:60]) for e in d["events"]
         if e[1] in ("stdout", "stdout_error") and e[3] == seat and "DL pocket.spike" in e[5]]
    print(rep.split("/")[-1], m[:6])
