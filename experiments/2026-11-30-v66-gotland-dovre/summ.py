"""summary of run66 / run_adopt jsonl: per game our side (the *log folder) Ti, opp Ti, win, conn, errors."""
import json, sys
for fn in sys.argv[1:]:
    print('#', fn)
    for l in open(fn):
        r = json.loads(l)
        us = 'A' if r['A'].endswith('log') else 'B'
        op = 'B' if us == 'A' else 'A'
        opn = r[op]
        conn = r.get('conn', {}).get(us, {})
        print('%-8s s%s seat %s vs %-12s %s Ti %6s opp %6s cond %-18s t%-4s conn %s h200 %s err %s o10 %s tb %s tle %s' % (
            r['map'], r['seed'], us, opn, 'W' if r['winner'] == us else 'L', r['ti' + us], r['ti' + op], r['cond'], r['turns'],
            conn, r.get('h200', {}).get(us) if r.get('h200') else '-', r['errors'], r['over10'], r['tracebacks'], r['tled']))
