"""dl.py LIST OUTROOT META.jsonl : LIST lines 'matchid label focusTeamId'. Saves OUTROOT/<label>/<label>_<map>_<seat>.r26
(seat = focus team's side) and one meta line per game (no raw match info kept)."""
import json, subprocess, sys, os
lst, root, meta = sys.argv[1:4]
F = '/home/user/florent-code-league/.venv/bin/fcode'
mf = open(meta, 'a')
for line in open(lst):
    if not line.strip(): continue
    mid, lab, team = line.split()
    out = os.path.join(root, lab); os.makedirs(out, exist_ok=True)
    for t in range(3):
        r = subprocess.run(['timeout', '90', F, 'match', 'info', mid, '--json'], capture_output=True, text=True)
        if r.returncode == 0: break
    info = json.loads(r.stdout); m = info['match']
    seat = 'A' if m['teamAId'] == team else 'B'
    for g in info['games']:
        f = '%s/%s_%s_%s.r26' % (out, lab, g['mapName'], seat)
        mf.write(json.dumps({'mid': mid, 'label': lab, 'seat': seat, 'A': m['teamAName'], 'B': m['teamBName'],
            'vA': m['teamAVersion'], 'vB': m['teamBVersion'], 'game': g['gameNumber'], 'map': g['mapName'],
            'winSide': g['winnerSide'], 'wc': g['winCondition'], 'turns': g['turnsPlayed'],
            'turA': g.get('turretsA'), 'turB': g.get('turretsB'), 'file': f}) + '\n'); mf.flush()
        if os.path.exists(f) and os.path.getsize(f) > 0: continue
        for t in range(3):
            r = subprocess.run(['timeout', '150', F, 'match', 'replay', mid, '--game', str(g['gameNumber']), '--output', f],
                               capture_output=True, text=True)
            if r.returncode == 0: break
        else:
            print('FAIL', lab, g['mapName'], flush=True)
    print('done', lab, flush=True)
