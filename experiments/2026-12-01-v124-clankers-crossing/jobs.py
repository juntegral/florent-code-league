"""Write a jobs file: jobs.py OUT ARMS OPPS MAP SEAT SEEDS  (comma lists; SEEDS like 1-6). OPPS: puppet slugs (pup:...)
or rusht / cutt / spiker / sentry / mirror."""
import sys

out, arms, opps, m, s, seeds = sys.argv[1:7]
a, b = seeds.split('-')
with open(out, 'a') as f:
    for arm in arms.split(','):
        for o in opps.split(','):
            for sd in range(int(a), int(b) + 1):
                f.write('%s %s %s %s %d\n' % (arm, o, m, s, sd))
