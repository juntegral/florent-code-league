#!/usr/bin/env python3
"""v102 batch-3 driver (replaces b3.sh's fixed grid): paired games with early drop, at most PAR games at once.
Cells "map:seat:ARM,ARM:pup,pup"; opponents RUSHT, CUTT, the mirror (base) and the cell's puppets (S/pup/<pup>_<map>_<seat>).
Phases run in order; after every seed of a cell an arm with a new loss (base W -> arm L, same opp and seed) is dropped for
good (S/drop3.json). Games go to S/r_<map>_<seat>.jsonl (g102.py rows; a game already there is not played again).
  python3 -I drv3.py S PAR PHASE ...      PHASE = "SEEDS|cell;cell;..." (SEEDS like 1-6), or "SEEDS|alive" = every cell
                                          named in an earlier phase with an arm still alive
Replays are decoded and deleted by g102.play."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
sys.path.insert(0, HERE)
import g102  # noqa: E402  (g102 sets gate.play to its decoding play)

gate = g102.gate
S, PAR = ARGS[0], int(ARGS[1])
DROP_P = os.path.join(S, "drop3.json")
drop = json.load(open(DROP_P)) if os.path.exists(DROP_P) else {}


def seeds_of(s):
    a, b = s.split("-")
    return list(range(int(a), int(b) + 1))


def parse(c):
    m, s, arms, pups = c.split(":")
    return m, s, arms.split(","), pups.split(",")


def rows_of(m, s):
    p = os.path.join(S, "r_%s_%s.jsonl" % (m, s))
    out = {}
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l)
            if not r.get("fail"):
                out[(r["us"], r["opp"], r["seed"])] = r
    return out


def run_cell(c, seed, ex):
    m, s, arms, pups = parse(c)
    alive = [a for a in arms if "%s:%s:%s" % (m, s, a) not in drop]
    if not alive:
        return
    opps = [("rusht", S + "/ar/rusht"), ("cutt", S + "/ar/cutt"), ("mirror", S + "/ar/v75")]
    opps += [(p, "%s/pup/%s_%s_%s" % (S, p, m, s)) for p in pups]
    us = [("base", S + "/ar/v75")] + [(a, S + "/ar/" + a) for a in alive]
    have = rows_of(m, s)
    jobs = [(u, ud, on, od, m, s, seed) for (on, od) in opps for (u, ud) in us if (u, on, seed) not in have]
    f = open(os.path.join(S, "r_%s_%s.jsonl" % (m, s)), "a")
    for d in ex.map(lambda j: g102.play(j, S + "/g"), jobs):
        f.write(json.dumps(d) + "\n")
        f.flush()
    f.close()
    have = rows_of(m, s)
    for a in alive:
        for on, _ in opps:
            b, v = have.get(("base", on, seed)), have.get((a, on, seed))
            if b and v and b.get("us_w") and not v.get("us_w"):
                drop["%s:%s:%s" % (m, s, a)] = "%s s%d base W r%s -> L r%s" % (on, seed, b.get("turns"), v.get("turns"))
                json.dump(drop, open(DROP_P, "w"), indent=0)
                print("DROP", m, s, a, drop["%s:%s:%s" % (m, s, a)], flush=True)
                break
    print("SEED", m, s, seed, "alive", [a for a in alive if "%s:%s:%s" % (m, s, a) not in drop], flush=True)


named = []
with ThreadPoolExecutor(PAR) as ex:
    for ph in ARGS[2:]:
        sd, cells = ph.split("|")
        cells = named[:] if cells == "alive" else cells.split(";")
        for c in cells:
            if c not in named:
                named.append(c)
        for c in cells:
            for seed in seeds_of(sd):
                run_cell(c, seed, ex)
        print("PHASE", ph, "DONE", flush=True)
print("DRV3 DONE")
