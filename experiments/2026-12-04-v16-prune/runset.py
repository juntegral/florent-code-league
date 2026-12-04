"""usage: python3 runset.py BOTDIR TAG  -> runs the game set 2 at a time, prints a line per game, writes TAG.txt"""
import sys, subprocess, json, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meas import meas

S = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/'
WT = '/home/user/florent-code-league/.claude/worktrees/agent-a13b8f66635562597'
FC = '/home/user/florent-code-league/.venv/bin/fcode'
OPP = {'topraid': WT + '/experiments/2026-12-02-v16/opp_topraid', 'cutt': S + 'opp/cutt', 'v75': S + 'opp/v75', 'base': S + 'agH/base'}
MAPS = os.environ.get('MAPS', 'aland,lofoten,dovre,tjorn,fano,hallands').split(',')
OPPS = os.environ.get('OPPS', 'topraid,cutt').split(',')
SEEDS = [int(x) for x in os.environ.get('SEEDS', '1').split(',')]


def one(job):
    bot, tag, opp, mp, seed, side = job
    rp = '%sagH/rp_%s_%s_%s_%d_%s.r26' % (S, tag, opp, mp, seed, side)
    a, b = (bot, OPP[opp]) if side == 'A' else (OPP[opp], bot)
    p = subprocess.run([FC, 'run', a, b, 'maps/%s.map26' % mp, '--seed', str(seed), '--tle', '10', '--json',
                        '--replay', rp], cwd=WT, capture_output=True, text=True)
    err = p.stderr.count('V16ERR') + p.stderr.lower().count('traceback')
    tle = p.stderr.lower().count('time limit') + p.stderr.lower().count('tle')
    try:
        r = meas(rp, side)
    except Exception as e:
        r = {'fail': str(e)[:80]}
    os.remove(rp) if os.path.exists(rp) else None
    line = '%s %s %s s%d %s err=%d tle=%d %s' % (tag, opp, mp, seed, side, err, tle,
                                                  ' '.join('%s=%s' % kv for kv in r.items()))
    if err or tle:
        with open('%sagH/err_%s_%s_%s_%s.txt' % (S, tag, opp, mp, side), 'w') as f:
            f.write(p.stderr[-5000:])
    print(line, flush=True)
    return line


if __name__ == '__main__':
    bot, tag = sys.argv[1], sys.argv[2]
    jobs = [(bot, tag, o, m, s, sd) for m in MAPS for o in OPPS for s in SEEDS for sd in ('A', 'B')]
    with ThreadPoolExecutor(2) as ex:
        lines = list(ex.map(one, jobs))
    open('%sagH/%s.txt' % (S, tag), 'w').write('\n'.join(lines) + '\n')
