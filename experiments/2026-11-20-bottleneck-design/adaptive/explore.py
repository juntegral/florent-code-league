import json, statistics as S, sys
rows=[json.loads(l) for l in open(sys.argv[1])]
war=[r for r in rows if r.get('mode')!='eco']
def med(x):
    x=[v for v in x if v is not None]
    return ("%g"%S.median(x) if x else "-")+"(n%d)"%len(x)
def q(x):
    x=sorted(v for v in x if v is not None)
    if not x: return "-"
    return "%d/%g/%d"%(x[0],S.median(x),x[-1])
opps=sorted(set(r['opponent'] for r in war))
for o in opps:
    g=[r for r in war if r['opponent']==o]
    print("==",o,"games",len(g),"won",sum(r['won'] for r in g),"GO",sum(r['go'] is not None for r in g))
    def firsts(kind, cond, col):
        out=[]
        for r in g:
            v=[e[col] for e in r['ent'][kind] if cond(e) and e[col] is not None]
            out.append(min(v) if v else None)
        return out
    print("  ebot in our half first       ", q([r['first']['ebot_half'] for r in g]))
    print("  ebot first seen              ", q([min([b[1] for b in r['bots'] if b[1] is not None],default=None) for r in g]))
    print("  ebot first in core vision    ", q([min([b[2] for b in r['bots'] if b[2] is not None],default=None) for r in g]))
    print("  ebot first cheb<=4 of core   ", q([min([b[3] for b in r['bots'] if b[3] is not None],default=None) for r in g]))
    for kind,lab,cond in (("spike","spike in our half",lambda e:e[3]),("spike","spike cheb<=6",lambda e:e[2]<=6),
                          ("sentinel","sentinel cheb<=7",lambda e:e[2]<=7),("sentinel","sentinel core_line",lambda e:e[5]),
                          ("gunner","gunner our half",lambda e:e[3]),("launcher","launcher any",lambda e:True),
                          ("barrier","barrier cheb<=2",lambda e:e[2]<=2),("barrier","barrier our half",lambda e:e[3]),
                          ("conveyor","conveyor cheb<=3",lambda e:e[2]<=3),("conveyor","conveyor our half",lambda e:e[3]),("harvester","harvester our half",lambda e:e[3])):
        b=firsts(kind,cond,0); s=firsts(kind,cond,1)
        print("  %-28s born min/med/max %-14s games %2d | seen %-14s games %2d"%(lab,q(b),sum(v is not None for v in b),q(s),sum(v is not None for v in s)))
    for k in ("attack_on_us","our_bld_lost","our_bot_hit","our_bot_lost","core_hit"):
        print("  first %-22s"%k, q([r['first'][k] for r in g]), "games", sum(r['first'][k] is not None for r in g))
    from collections import Counter
    print("  core first hit by", Counter(tuple(r['first']['core_hit_by'] or []) for r in g if r['first']['core_hit'] is not None))
    print("  GO round", q([r['go'] for r in g]))
