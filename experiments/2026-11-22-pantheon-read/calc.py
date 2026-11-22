# numbers for docs/reference-pantheon-cambc.md
tot_ms, turns = 6483, 6070            # postmortem.tex:1746
print("avg self us per profiled turn", round(tot_ms*1000/turns))
print("update_at calls/turn", round(470546/turns,1), "us/turn", round(883.9*1000/turns))   # :1755
print("update (whole) us/turn", round(336.7*1000/turns))   # :1756
print("budget ratio ours/theirs", 10000/2000)               # florent-docs:874, pm:1706
print("bits ours max / theirs max", 44*24, 50*50, round(44*24/2500,2), 30*30)  # R-MAP-01
# conveyor route cost, closed form vs loop, Florent +1%/conveyor
def loop(d,s): return sum(3*(s+0.01*k) for k in range(d))
def closed(d,s): return 3*d*s+0.015*d*(d-1)
for d in (5,10,20): print("route", d, round(loop(d,1.2),3), round(closed(d,1.2),3))
# ring of barriers around one harvester (7 tiles, 1 output conveyor), base 3 Ti, +1% each
print("ring base Ti at scale 1.0", 7*3, "scale add", 7, "%")
# exchange: barrier 30 HP / builder 2 dmg per hit (R-BAR-01, R-ATK-*)
print("builder hits to break barrier", 30//2, "Ti", 30//2*2)
# spike vs heal per round (R-SPK-01 12/4, R-HEAL-01 +4/action)
print("spike dmg/round", 12/4, "one healer hp/round", 4)
# sentinel vs core heal (florent-docs sentinel 18 per 2 rounds)
import math
print("sentinel dmg/round", 18/2, "healers to out-heal", math.floor(9/4)+1)
