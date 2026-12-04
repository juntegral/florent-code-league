import json, subprocess, sys
F = '/home/user/florent-code-league/.venv/bin/fcode'; us = '58d68446-8985-42f0-bf52-362e697f0fbb'
d = json.load(open(sys.argv[1])); out = open(sys.argv[2], 'w')
for m in d['matches']:
    r = subprocess.run(['timeout', '60', F, 'match', 'info', m['id'], '--json'], capture_output=True, text=True)
    if r.returncode: print('FAIL', m['id']); continue
    info = json.loads(r.stdout); mm = info['match']
    seat = 'A' if mm['teamAId'] == us else 'B'; opp = mm['teamBName'] if seat == 'A' else mm['teamAName']
    ver = mm['teamAVersion'] if seat == 'A' else mm['teamBVersion']
    orat = mm['teamBRating'] if seat == 'A' else mm['teamARating']
    for g in info['games']:
        out.write(json.dumps({'mid': m['id'][:8], 'opp': opp, 'orat': orat, 'ver': ver, 'seat': seat, 'map': g['mapName'], 'win': int(g['winnerSide'].upper() == seat), 'wc': g['winCondition'], 'turns': g['turnsPlayed']}) + '\n')
