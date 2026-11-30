"""v76 jobs (run72.py form `map seed A B`): ARM on hallands / samso, both seats, seeds 1-2, vs clxb, the squad-off device
(ARMnv vs clxb; ARMnv must exist, mk76.py), rusht, cutt, the V75 mirror (arm vs v75 in both seats; v75 vs v75 once per
seed), and on samso the TF proxy (tfx_samsoA / B, experiments/2026-11-29-v64-close/mkproxy.py).
  python3 -I mkjobs76.py ARM [MAPS] [OPPS]  > jobs.txt   (OPPS: comma list of clxb,nv,rusht,cutt,v75,tf)"""
import sys
arm = sys.argv[1]
maps = (sys.argv[2] if len(sys.argv) > 2 else "hallands,samso").split(",")
opps = (sys.argv[3] if len(sys.argv) > 3 else "clxb,nv,rusht,cutt,v75,tf").split(",")
out = []
for m in maps:
    for s in (1, 2):
        for o in opps:
            if o == "tf":
                if m != "samso":
                    continue
                out += ["%s %d %s tfx_samsoB" % (m, s, arm), "%s %d tfx_samsoA %s" % (m, s, arm)]
            elif o == "nv":
                out += ["%s %d %snv clxb" % (m, s, arm), "%s %d clxb %snv" % (m, s, arm)]
            elif o == "v75" and arm == "v75":
                out.append("%s %d v75 v75" % (m, s))
            else:
                out += ["%s %d %s %s" % (m, s, arm, o), "%s %d %s %s" % (m, s, o, arm)]
print("\n".join(out))
