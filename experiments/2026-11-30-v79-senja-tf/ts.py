import sys
sys.path.insert(0,'/home/user/florent-code-league/.claude/worktrees/agent-a7b0731c7588e45ca/tools/replay'); import decode
d=decode.decode(sys.argv[1])
R=d['rounds']
ks=[k for k in ('titanium','titanium_collected','builder_bots','harvesters','core_hp','units','buildings') if k in R[0]['A']]
print(sorted(R[0]['A'].keys()))
for r in [int(x) for x in sys.argv[2].split(',')]:
    if r>=len(R): continue
    print(r, ' '.join('%s=%s'%(k[:6],R[r]['A'][k]) for k in ks), '|', ' '.join('%s=%s'%(k[:6],R[r]['B'][k]) for k in ks))
