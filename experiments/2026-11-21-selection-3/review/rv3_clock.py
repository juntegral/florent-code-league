#!/usr/bin/env python3
"""Review check 3 of docs/selection-argument-3.md (independent reviewer): the answer clock of turret.verify (5.1 items 1-2,
section 11 'b.ans = {.. "hp": last seen HP}') run on the rule arithmetic alone. Rules: spike 12 to each neighbour every 4
rounds, first strike the round after the build (R-SPK-01, probe D1-01); gunner 7 a round (doc:1080); heal +4 for each
healer a round, capped at max HP (R-HEAL-01, doc:1028); sentinel HP 40 (doc:1370). Turn order inside a round is not known
to the reviewer, so two observation points are run: the builder reads HP after the round's damage and heals ("end"), or
between our damage and the enemy heals ("mid").

Clock rule as written in 5.1 item 2: an answer is covered while (round - start) < clock; start = the round the answer was
first seen; "if the target's HP is lower than the value seen before, the clock restarts from that round" with
"seen before" = the last seen HP (section 11). The run reports whether the clock ever runs out (the next rung opens) in
200 rounds, and the same with an alternative rule (restart only when HP is below the HP at the clock's start, i.e. the
target is net losing HP over the clock).

  python3 -I experiments/2026-11-21-selection-3/review/rv3_clock.py > experiments/2026-11-21-selection-3/review/rv3_clock.txt
"""

MAXHP = 40


def run(kind, h, obs, rule, T=200):
    clock = 14 if kind == "spike" else 7
    hp = MAXHP
    seen = []
    start = 0
    ref = None
    last = None
    opened = None
    dead = None
    for t in range(1, T + 1):
        dmg = 0
        if kind == "spike" and (t - 1) % 4 == 0:      # built at round 0: strikes at +1, +5, +9, ...
            dmg = 12
        if kind == "gunner":
            dmg = 7
        hp -= dmg
        if hp <= 0:
            dead = t
            break
        mid = hp
        hp = min(MAXHP, hp + 4 * h)
        v = mid if obs == "mid" else hp
        seen.append(v)
        if last is None:
            start, ref = t, v
        elif rule == "last" and v < last:
            start = t
        elif rule == "start" and v < ref:
            start, ref = t, v
        last = v
        if t - start >= clock and opened is None:
            opened = t
            break
    return dead, opened, seen[:12]


def main():
    print(__doc__.split("\n\n")[0])
    for kind in ("spike", "gunner"):
        for h in (0, 1, 2):
            for obs in ("end", "mid"):
                for rule in ("last", "start"):
                    dead, opened, seen = run(kind, h, obs, rule)
                    print("%-6s h=%d obs=%-3s rule=%-5s | target gone r%s | next rung opens r%s | HP seen %s" % (
                        kind, h, obs, rule, dead, opened, seen))


if __name__ == "__main__":
    main()
