import sys
sys.path.insert(0,'/home/user/florent-code-league/.claude/worktrees/agent-a7b0731c7588e45ca/tools/replay'); import decode
d=decode.decode(sys.argv[1]); team=sys.argv[2]; r0,r1=int(sys.argv[3]),int(sys.argv[4]); pat=sys.argv[5] if len(sys.argv)>5 else ''
for e in d['events']:
    if e[1] in('stdout','stdout_error') and e[3]==team and r0<=e[0]<=r1:
        for l in e[5].splitlines():
            if pat in l: print(e[0], e[2] if len(e)>2 else '', l[:160])
