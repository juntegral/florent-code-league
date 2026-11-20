# Judge count: in v4d band combat games, GO->PLACE delay for wins (exposure of BREAK-AT-CORE, which hits while the
# place gate stays closed > at_core_wait=20 rounds after arrival). Arrival is not in the rows, so GO->PLACE delay is an
# upper bound on the wait. Input: other-win-path/links_rows.jsonl (no replay decoded).
import json, sys, collections
rows=[json.loads(l) for l in open(sys.argv[1])]
rows=[r for r in rows if 'held_out' not in r and r.get('mode')!='eco' and 'go' in r]
print('combat rows', len(rows))
by=collections.defaultdict(list)
for r in rows:
    if r.get('won') and r.get('go') is not None and r.get('place') is not None:
        by[r['opponent']].append(r['place']-r['go'])
for o,v in sorted(by.items()):
    v.sort(); print(f"{o:24s} wins with GO&PLACE {len(v):3d} | delay median {v[len(v)//2]} | >40 rounds: {sum(1 for d in v if d>40)} | >60: {sum(1 for d in v if d>60)}")
