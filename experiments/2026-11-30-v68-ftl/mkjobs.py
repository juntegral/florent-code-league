"""Job lines `map seed A B` for run66.py: each arm in both seats vs the opponents; opponents per our seat (TFX: TF's other seat).
  python3 -I mkjobs.py ARMS(comma) OPPS(comma: cur, op, tfx, rusht, cutt) SEEDS(comma) MAPS(comma) > jobs.txt"""
import sys
arms, opps, seeds, maps = (a.split(",") for a in sys.argv[1:5])
F = {"cur": "cur/v65", "op": "op/v65", "rusht": "cur/rusht", "cutt": "cur/cutt"}
seen = set()
for m in maps:
    for s in seeds:
        for a in arms:
            for o in opps:
                for us in "AB":
                    if o == "tfx":
                        of = "px/tfxh_%s%s" % (m, "B" if us == "A" else "A")
                    else:
                        of = F[o]
                    me = F.get(a, a + "/v65")
                    j = (m, s, me, of) if us == "A" else (m, s, of, me)
                    if j not in seen:
                        seen.add(j)
                        print(" ".join(j))
