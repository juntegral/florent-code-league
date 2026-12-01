"""(scratch paths: S = the build session's scratchpad with the upload folders under S/up; copy the folders there to rerun.)
panel.py X Y MAP... : X vs v54 and Y vs v54 on each bank map, both seats (3 processes at a time); per map our Ti for
X and Y and the difference; totals and wins. Prints errors (Traceback / exceptions in stderr) if any."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
S = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad'
F = '/home/user/florent-code-league/.venv/bin/fcode'
X, Y = sys.argv[1], sys.argv[2]
maps = sys.argv[3:]
opp = os.environ.get('OPP', 'v54')


def mp(m):
    return m if m.startswith('/') else '/home/user/florent-code-league/maps/bank/%s.map26' % m


def run(job):
    ent, m, seat = job
    a, b = (ent, opp) if seat == 'A' else (opp, ent)
    tag = 'pn_%s_%s_%s_%s' % (ent, opp, os.path.basename(m), seat)
    out = subprocess.run([F, 'run', S + '/up/' + a, S + '/up/' + b, mp(m), '--seed', '1', '--tle', '10', '--json'],
                         capture_output=True, text=True)
    bad = ('Traceback' in out.stderr) or ('xception' in out.stderr) or ('time' in out.stderr.lower() and 'limit' in out.stderr.lower())
    d = json.loads(out.stdout)
    us = d['a_titanium_collected'] if seat == 'A' else d['b_titanium_collected']
    th = d['b_titanium_collected'] if seat == 'A' else d['a_titanium_collected']
    won = d['winner'] == seat
    return job, us, th, won, d['win_condition'], bad, out.stderr[-300:] if bad else ''


jobs = [(e, m, s) for m in maps for e in (X, Y) for s in ('A', 'B')]
with ThreadPoolExecutor(3) as ex:
    res = list(ex.map(run, jobs))
wins = {X: 0, Y: 0}
up = dn = 0
by = {}
for job, us, th, won, cond, bad, err in res:
    by[job] = (us, th, won, cond, bad, err)
    if bad:
        print('ERROR', job, err)
tot = {X: 0, Y: 0}
for m in maps:
    line = '%-24s' % os.path.basename(m)
    for s in ('A', 'B'):
        ux = by[(X, m, s)]
        uy = by[(Y, m, s)]
        tot[X] += ux[0]
        tot[Y] += uy[0]
        wins[X] += ux[2]
        wins[Y] += uy[2]
        dlt = uy[0] - ux[0]
        up += dlt > 0
        dn += dlt < 0
        line += ' %s %6d %6d (%+6d) %s%s' % (s, ux[0], uy[0], dlt, 'W' if ux[2] else 'L', 'W' if uy[2] else 'L')
    print(line)
print('total %s %d  %s %d  diff %+d (%+.1f%%)  up %d down %d  wins %s %d %s %d' % (
    X, tot[X], Y, tot[Y], tot[Y] - tot[X], 100.0 * (tot[Y] - tot[X]) / max(1, tot[X]), up, dn, X, wins[X], Y, wins[Y]))
