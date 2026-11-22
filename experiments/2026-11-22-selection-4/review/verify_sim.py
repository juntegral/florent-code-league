#!/usr/bin/env python3
"""Independent review of docs/selection-argument-4.md 5.2 (strike.verify): the two stops and the re-fire rule as the text
states them, run on a toy round loop. A model [모형], not the engine: it checks what the written rule does, not the game.

  python3 -I experiments/2026-11-22-selection-4/review/verify_sim.py > experiments/2026-11-22-selection-4/review/verify_sim.txt

Model (choices of this reviewer, fixed before the first run):
  enemy core 500 HP; h healers heal 4 each at the start of a round when the core is below 500 (R-HEAL-01, R-CORE-07,
  R-HEAL-02 cap); then our sentinels run in a fixed order; a sentinel reads the HP at its turn (R-CORE-11) and, when
  active and its reload is 0 and the global ammo >= 10, fires 18 at the core (10 ammo, reload 2: doc:1706).
  the rule of 5.2, per sentinel: it keeps (round, HP read) at each of its shots; once it holds a shot two shots back, rho =
  (HP at that shot - HP now) / 4; stop 1 if rho <= 0; stop 2 if (HP now / rho) x 5 x built > ammo; at a stop h_s =
  max(0, ceil((9 built - rho) / 4)); a stopped sentinel re-fires when built has grown since its stop or ammo >=
  ammo_need(built, h_s); on a re-fire it forgets its shots and measures afresh. built = sentinels ever built (the squad
  word, bots/v12/squad.py:177 counts up only). Ammo inflow per round is a parameter (2 x Voltium income).
  Sentinels start firing at the rounds given in `start` (a staggered build). A sentinel listed in `dies` stops existing
  at that round (built does not go down)."""
import math


def ammo_need(n, h):
    if 9 * n <= 4 * h:
        return None
    return 10 * math.ceil(250.0 * n / (9 * n - 4 * h))


def run(name, start, h, ammo, inflow=0, dies=None, rounds=400, h_from=0):
    dies = dies or {}
    hp = 500
    S = [{"start": s, "reload": 0, "active": True, "shots": [], "stop": None, "h_s": 0, "built_at_stop": 0,
          "alive": True} for s in start]
    log = []
    stops = 0
    refires = 0
    for r in range(rounds):
        ammo += inflow
        if r >= h_from and hp < 500:
            hp = min(500, hp + 4 * h)
        built = sum(1 for s in S if s["start"] <= r)       # counts up only
        for i, s in enumerate(S):
            if i in dies and r >= dies[i]:
                s["alive"] = False
            if not s["alive"] or r < s["start"]:
                continue
            if s["reload"] > 0:
                s["reload"] -= 1
                continue
            if not s["active"]:
                need = ammo_need(built, s["h_s"])
                if built > s["built_at_stop"] or (need is not None and ammo >= need):
                    s["active"] = True
                    s["shots"] = []
                    refires += 1
                    log.append("r%d s%d re-fire (built %d, ammo %d, h_s %d)" % (r, i, built, ammo, s["h_s"]))
                else:
                    continue
            if len(s["shots"]) >= 2:
                r0, hp0 = s["shots"][-2]
                rho = (hp0 - hp) / 4.0
                why = None
                if rho <= 0:
                    why = 1
                elif hp / rho * 5 * built > ammo:
                    why = 2
                if why:
                    s["active"] = False
                    s["h_s"] = max(0, math.ceil((9 * built - rho) / 4.0))
                    s["built_at_stop"] = built
                    stops += 1
                    log.append("r%d s%d stop %d (rho %.1f, built %d, ammo %d, HP %d, h_s %d)" % (r, i, why, rho, built, ammo, hp, s["h_s"]))
                    continue
            if ammo < 10:
                continue
            s["shots"].append((r, hp))
            hp -= 18
            ammo -= 10
            s["reload"] = 1          # fires again two rounds later
            if hp <= 0:
                return "%-58s killed at r%d, stops %d, re-fires %d, ammo left %d" % (name, r, stops, refires, ammo), log
    act = sum(1 for s in S if s["alive"] and s["active"])
    return "%-58s NOT killed in %d rounds: HP %d, stops %d, re-fires %d, ammo %d, active sentinels at end %d" % (
        name, rounds, hp, stops, refires, ammo, act), log


CASES = [
    ("a n=2 together, h=0, ammo 280 (ammo_need(2,0)=280)", dict(start=[0, 0], h=0, ammo=280)),
    ("b n=4 together, h=0, ammo 280", dict(start=[0, 0, 0, 0], h=0, ammo=280)),
    ("c n=3 staggered 0/1/3, h=0, ammo 300", dict(start=[0, 1, 3], h=0, ammo=300)),
    ("d n=3 together, h=1, ammo 400 (need 330)", dict(start=[0, 0, 0], h=1, ammo=400)),
    ("e n=4 staggered 0/0/5/9, h=0, ammo 400", dict(start=[0, 0, 5, 9], h=0, ammo=400)),
    ("f n=3 together, h=0, ammo 400, one dies at r6", dict(start=[0, 0, 0], h=0, ammo=400, dies={2: 6})),
    ("g n=4 together, h=0, ammo 600, one dies at r4", dict(start=[0, 0, 0, 0], h=0, ammo=600, dies={3: 4})),
    ("h n=2 together, h=1, ammo 280, inflow 5", dict(start=[0, 0], h=1, ammo=280, inflow=5)),
    ("i n=2 together, h=2, ammo 280, inflow 5", dict(start=[0, 0], h=2, ammo=280, inflow=5)),
    ("j n=2 then +1 at r20, +1 at r40, h=2, ammo 280, inflow 5", dict(start=[0, 0, 20, 40], h=2, ammo=280, inflow=5)),
    ("k n=4 together, h=2, ammo 400 (need 360), inflow 0", dict(start=[0, 0, 0, 0], h=2, ammo=400)),
]
for name, kw in CASES:
    line, log = run(name, **kw)
    print(line)
    for x in log[:8]:
        print("      " + x)
    if len(log) > 8:
        print("      ... %d more events" % (len(log) - 8))
print("\nEXIT lines: none")
