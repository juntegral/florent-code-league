"""jobs.py MAPS SEEDS OPPS BOT... -> job lines (both seats) for rungames.py. MAPS / SEEDS / OPPS comma lists."""
import sys
maps, seeds, opps = (x.split(",") for x in sys.argv[1:4])
for m in maps:
    for s in seeds:
        for b in sys.argv[4:]:
            for o in opps:
                print(m, s, b, o)
                print(m, s, o, b)
