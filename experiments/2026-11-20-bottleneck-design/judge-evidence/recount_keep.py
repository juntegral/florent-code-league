# Judge recount from protect-income/keep.jsonl (no games run, no replays decoded)
import json, collections, sys
rows=[json.loads(l) for l in open(sys.argv[1])]
weak={'Pantheon','Big O','The Flotte Experience','Lorem Ipsum'}
near={'fano','tjorn','heimaey','senja'}
def b140(r): return r['vc_round'].get('140') is not None or (r.get('vc_final') or 0)>=140
print('per opponent: n | banked140 ever | banked140 & PLACE | banked140 & won | not140 & won | won total')
for opp in sorted({r['opponent'] for r in rows}):
    R=[r for r in rows if r['opponent']==opp]
    B=[r for r in R if r['vc_round'].get('140') is not None]
    print(f"{opp:24s} n {len(R):3d} | b140 {len(B):3d} | b140&PLACE {sum(1 for r in B if r['place']):3d} | b140&won {sum(1 for r in B if r['won']):3d} | not140&won {sum(1 for r in R if r['won'] and r['vc_round'].get('140') is None):3d} | won {sum(r['won'] for r in R):3d}")
print()
print('weak four, near maps, banked140 by r80 vs not; and cut-free-but-banked games outcome')
for opp in sorted(weak):
    R=[r for r in rows if r['opponent']==opp and r['map'] in near]
    nocut_b=[r for r in R if r['cut'] is None and r['vc_round'].get('140') is not None]
    print(f"{opp:24s} near n {len(R)} | no cut & b140 {len(nocut_b)} PLACE {sum(1 for r in nocut_b if r['place'])} won {sum(r['won'] for r in nocut_b)}")
