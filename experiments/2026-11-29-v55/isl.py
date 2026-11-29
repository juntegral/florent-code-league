"""isl.py : bank maps with a pit wider than the crossable width (economy maps for the bot), with size and ore counts."""
import os, sys
sys.path.insert(0, '/home/user/florent-code-league/.claude/worktrees/agent-ac53fba40233cbbd7/tools/mapgen')
import mapcodec
D = '/home/user/florent-code-league/maps/bank'
out = []
for n in sorted(os.listdir(D)):
    if not n.endswith('.map26'):
        continue
    m = mapcodec.read(os.path.join(D, n))
    p = m['pit']
    if not p:
        continue
    flat = ''.join(''.join(map(str, r)) if not isinstance(r, str) else r for r in m['rows'])
    out.append((n, m['width'], m['height'], p['axis'], p['at'], p['width'], m['game_mode'], len(m['cores'])))
for o in out:
    print(*o)
print(len(out))
