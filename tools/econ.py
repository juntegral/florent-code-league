#!/usr/bin/env python3
"""Economy arithmetic for Florent Code League, from the constants in docs/florent-docs.md.

Every constant carries the line of docs/florent-docs.md it comes from (DOC column).
Everything printed is computed here; nothing is a match observation. Lines tagged [model]
depend on a stated assumption and are not rule facts.

Run: python3 tools/econ.py            (all sections)
     python3 tools/econ.py --section payback
"""
import argparse
import math

# name: (value, docs/florent-docs.md line)
C = {
    "ROUNDS": (1000, 813),
    "START_TI": (500, 1683),
    "PASSIVE_AMOUNT": (10, 1326),
    "PASSIVE_INTERVAL": (4, 1326),
    "STACK": (10, 1159),
    "UNIT_CAP": (50, 866),
    "CORE_HP": (500, 897),
    "BOT_HP": (40, 958),
    "BOT_COST": (30, 958),
    "BOT_ATTACK_DMG": (2, 1016),
    "BOT_ATTACK_COST": (2, 1016),
    "HEAL_HP": (4, 1028),
    "HEAL_COST": (1, 1028),
    "GUNNER_HP": (25, 1080), "GUNNER_COST": (20, 1080), "GUNNER_DMG": (7, 1080),
    "GUNNER_AMMO": (4, 1080), "GUNNER_RELOAD": (1, 1080), "GUNNER_R2": (13, 1080),
    "SENTINEL_HP": (40, 1090), "SENTINEL_COST": (30, 1090), "SENTINEL_DMG": (18, 1090),
    "SENTINEL_AMMO": (10, 1090), "SENTINEL_RELOAD": (2, 1090), "SENTINEL_R2": (32, 1090),
    "LAUNCHER_HP": (30, 1100), "LAUNCHER_COST": (20, 1100), "LAUNCHER_THROW_R2": (26, 1100),
    "SPIKE_HP": (40, 1119), "SPIKE_COST": (20, 1119), "SPIKE_DMG": (12, 1119),
    "SPIKE_RELOAD": (4, 1119),
    "CONVEYOR_HP": (20, 1376), "CONVEYOR_COST": (3, 1169),
    "SPLITTER_HP": (20, 1376), "SPLITTER_COST": (6, 1183),
    "HARVESTER_HP": (30, 1219), "HARVESTER_COST": (20, 1219),
    "HARVESTER_OUT": (10, 1219), "HARVESTER_INTERVAL": (4, 1219),
    "BARRIER_HP": (30, 1259), "BARRIER_COST": (3, 1259),
    "MINE_HP": (5, 1276), "MINE_COST": (6, 1276), "MINE_DMG": (40, 1276),
    "AMMO_PER_VOLTIUM": (2, 917),
    "ROTATE_COST": (10, 1147),
}
# cost-scale increments per entity built, docs/florent-docs.md:1334 (mine: :1276)
SCALE_INC = {"conveyor": 0.01, "splitter": 0.01, "barrier": 0.01, "mine": 0.01,
             "harvester": 0.05, "launcher": 0.10, "spike": 0.10,
             "bot": 0.20, "gunner": 0.20, "sentinel": 0.20}
BASE = {"conveyor": "CONVEYOR_COST", "splitter": "SPLITTER_COST", "barrier": "BARRIER_COST",
        "mine": "MINE_COST", "harvester": "HARVESTER_COST", "launcher": "LAUNCHER_COST",
        "spike": "SPIKE_COST", "bot": "BOT_COST", "gunner": "GUNNER_COST",
        "sentinel": "SENTINEL_COST"}


def v(name):
    return C[name][0]


def cost(kind, scale_pct):
    """floor(scale * base), docs/florent-docs.md:1688. scale in integer percent to avoid float error."""
    return (v(BASE[kind]) * scale_pct) // 100


class Ledger:
    """Tracks the cost scale (integer percent) through a build order."""

    def __init__(self):
        self.scale = 100
        self.spent = 0

    def buy(self, kind, n=1):
        total = 0
        for _ in range(n):
            c = cost(kind, self.scale)
            total += c
            self.scale += round(SCALE_INC[kind] * 100)
        self.spent += total
        return total


def sec_constants():
    print("== constants (value, docs/florent-docs.md line) ==")
    for k, (val, line) in C.items():
        print(f"  {k:20s} {val:6}   :{line}")
    print("  scale increments per build (:1334, mine :1276):", SCALE_INC)
    print("  cost = floor(scale * base) (:1688)")


def sec_passive():
    print("== passive income ==")
    rate = v("PASSIVE_AMOUNT") / v("PASSIVE_INTERVAL")
    print(f"  rate = {v('PASSIVE_AMOUNT')}/{v('PASSIVE_INTERVAL')} = {rate} Ti/round (:1326)")
    hi = v("ROUNDS") // v("PASSIVE_INTERVAL")
    print(f"  payouts in {v('ROUNDS')} rounds: {hi} -> {hi * v('PASSIVE_AMOUNT')} Ti; with the start {v('START_TI')}: "
          f"{v('START_TI') + hi * v('PASSIVE_AMOUNT')} Ti to spend with no harvester")
    print("  observed (the doc gives only the rate): the balance rises at the start of rounds 4, 8, 12, ... and once more")
    print("  after the last round. experiments/2026-11-19-env/m5_rules.txt LAB=misc: final 2918 = 500 - 82 spent")
    print("  (bots 30+36, mine 8, conveyor 4, barrier 4) + 2500, and 'titanium collected' stayed 0 -> passive is not 'collected'")


def sec_bots():
    print("== builder bot cost by count (each bot +20% scale, :1334) ==")
    print("  n  cost_of_nth  cumulative  scale_after%  left_of_500")
    L = Ledger()
    for n in range(1, 13):
        c = L.buy("bot")
        print(f"  {n:2d}  {c:10d}  {L.spent:10d}  {L.scale:11d}  {v('START_TI') - L.spent:11d}")
    print("  (scale also multiplies every later harvester, conveyor and turret)")


def sec_payback():
    print("== harvester payback (Ti harvester, delivered to the core) ==")
    rate = v("HARVESTER_OUT") / v("HARVESTER_INTERVAL")
    print(f"  output {v('HARVESTER_OUT')} per {v('HARVESTER_INTERVAL')} rounds = {rate} Ti/round (:1219); first stack on the build round (:1223)")
    print("  cost of (1 harvester + L conveyors) at a given scale, and rounds of its own output to repay it")
    print("  (conveyor +1% each is applied while laying the chain; the harvester is bought first)")
    print("  scale%   L=0          L=2          L=5          L=10         L=20")
    for s in (100, 120, 160, 200, 260, 300, 400, 600):
        row = []
        for L in (0, 2, 5, 10, 20):
            led = Ledger()
            led.scale = s
            led.buy("harvester")
            led.buy("conveyor", L)
            row.append(f"{led.spent:4d}Ti/{math.ceil(led.spent / rate):4d}r")
        print(f"  {s:5d}   " + "  ".join(row))
    print("  transport delay: one tile per round per stack (:1159) -> a chain of L conveyors delays arrival by about L rounds [model: one hop per round]")
    print("  value of one connected harvester from round t to the end, in 'titanium collected' (tiebreak 1, :813):")
    for t in (20, 50, 100, 200, 400, 700, 900):
        print(f"    connected at round {t:3d}: {rate * (v('ROUNDS') - t):7.0f} Ti")
    print("  a conveyor carries one stack per round (:1169) and a harvester makes one per 4 rounds,"
          f" so one trunk conveyor line can carry {v('HARVESTER_INTERVAL')} harvesters [model: no blocking]")


def sec_extra_bot():
    print("== is one more builder bot worth it? [model] ==")
    rate = v("HARVESTER_OUT") / v("HARVESTER_INTERVAL")
    print("  cost of the k-th bot = its price + 20% on everything bought after it.")
    print("  break-even = rounds of ONE harvester's output that repay it; the bot is worth it if it")
    print("  connects one harvester that many rounds earlier (or connects one that would not be connected).")
    print("  k   price  +20% of later spend S=200  S=500   break-even rounds (S=200 / S=500)")
    L = Ledger()
    for k in range(1, 11):
        p = L.buy("bot")
        t200 = p + 0.2 * 200
        t500 = p + 0.2 * 500
        print(f"  {k:2d}  {p:5d}  {t200:22.0f}  {t500:6.0f}   {t200 / rate:6.0f} / {t500 / rate:4.0f}")
    print("  'later spend at base prices' S is an input, not a rule: 200 = about 5 harvesters with short chains, 500 = a larger build")


def sec_combat():
    print("== damage, cost and time to destroy ==")
    print("  builder bot attack: 2 damage for 2 Ti per action, buildings only, orthogonally adjacent (:1016)")
    print("  target        HP   bot-hits  Ti   rounds with 1/2/4/8 bots")
    for name, hp in (("conveyor", "CONVEYOR_HP"), ("mine", "MINE_HP"), ("gunner", "GUNNER_HP"),
                     ("harvester", "HARVESTER_HP"), ("barrier", "BARRIER_HP"), ("launcher", "LAUNCHER_HP"),
                     ("sentinel", "SENTINEL_HP"), ("spike", "SPIKE_HP"), ("core", "CORE_HP")):
        h = v(hp)
        hits = math.ceil(h / v("BOT_ATTACK_DMG"))
        print(f"  {name:10s} {h:5d}  {hits:7d}  {hits * v('BOT_ATTACK_COST'):4d}  "
              + "/".join(str(math.ceil(hits / n)) for n in (1, 2, 4, 8)))
    print("  the 2x2 core has 8 orthogonally adjacent tiles (2 per side) -> at most 8 bots hit it at once: "
          f"{8 * v('BOT_ATTACK_DMG')} damage/round, {math.ceil(v('CORE_HP') / (8 * v('BOT_ATTACK_DMG')))} rounds")
    print(f"  heal: {v('HEAL_HP')} HP for {v('HEAL_COST')} Ti per action (:1028) -> one healer cancels "
          f"{v('HEAL_HP') // v('BOT_ATTACK_DMG')} attackers at {v('HEAL_COST')}/{v('HEAL_HP') // v('BOT_ATTACK_DMG') * v('BOT_ATTACK_COST')} of their Ti;"
          " healers need the same 8 tiles (or tiles next to the damaged building)")
    print("  attackers a, healers h on the 8 core tiles: net core damage/round = 2a - 4h")
    for a in range(1, 9):
        cells = []
        for h in range(0, 9 - a):
            net = 2 * a - 4 * h
            cells.append(f"h={h}:{'never' if net <= 0 else str(math.ceil(v('CORE_HP') / net)) + 'r'}")
        print(f"    a={a}: " + "  ".join(cells))
    print("  turrets (ammo comes only from Voltium, 2 ammo per Voltium, :917; a Voltium harvester gives 2.5 V/round = 5 ammo/round):")
    for name in ("GUNNER", "SENTINEL"):
        dmg, ammo, rel = v(name + "_DMG"), v(name + "_AMMO"), v(name + "_RELOAD")
        print(f"    {name.lower():8s} {dmg / rel:4.1f} dmg/round at {ammo / rel:4.1f} ammo/round = {ammo / rel / 2:4.2f} Voltium/round; "
              f"{dmg / ammo:4.2f} dmg/ammo; shots to kill a bot {math.ceil(v('BOT_HP') / dmg)} ({math.ceil(v('BOT_HP') / dmg) * ammo} ammo), "
              f"the core {math.ceil(v('CORE_HP') / dmg)} ({math.ceil(v('CORE_HP') / dmg) * ammo} ammo, "
              f"{math.ceil(v('CORE_HP') / dmg) * rel} rounds for one turret, "
              f"{math.ceil(v('CORE_HP') / dmg) * ammo / 2 / 2.5:.0f} rounds of one Voltium harvester)")
    sd, sr = v("SPIKE_DMG"), v("SPIKE_RELOAD")
    strikes = math.ceil(v("BOT_HP") / sd)
    print(f"    spike    {sd} to every enemy on its 8 neighbours every {sr} rounds, no ammo (:1119): {sd / sr} dmg/round per target; "
          f"a bot dies on strike {strikes}, i.e. {(strikes - 1) * sr} rounds after the first strike; in that time the bot deals at most "
          f"{((strikes - 1) * sr + 1) * v('BOT_ATTACK_DMG')} damage")
    print(f"    mine     {v('MINE_DMG')} damage once to the first enemy bot arriving (:1276) = one full-health bot for {v('MINE_COST')} Ti base (bot {v('BOT_COST')} Ti base, +20% scale)")
    print("  cost-to-kill ratios at base prices (defender's building cost vs attacker's Ti to destroy it with bots):")
    for name, cst, hp in (("conveyor", "CONVEYOR_COST", "CONVEYOR_HP"), ("harvester", "HARVESTER_COST", "HARVESTER_HP"),
                          ("barrier", "BARRIER_COST", "BARRIER_HP"), ("spike", "SPIKE_COST", "SPIKE_HP"),
                          ("gunner", "GUNNER_COST", "GUNNER_HP"), ("sentinel", "SENTINEL_COST", "SENTINEL_HP")):
        hits = math.ceil(v(hp) / v("BOT_ATTACK_DMG"))
        print(f"    {name:10s} build {v(cst):3d} Ti   destroy {hits * v('BOT_ATTACK_COST'):3d} Ti and {hits:3d} bot-rounds")


def sec_tiebreak():
    print("== what decides the round-1000 tiebreak (:813) ==")
    rate = v("HARVESTER_OUT") / v("HARVESTER_INTERVAL")
    print("  order: titanium collected > harvesters > titanium stored > coin flip (:813)")
    print("  'collected' = titanium delivered to the core (:1676); passive income is not counted")
    print("  (observed: experiments/2026-11-19-env/m5_rules.txt). Spending does not reduce it.")
    print(f"  collected = sum over connected Ti harvesters of {rate} * (rounds connected)  [model: no blocking, chain intact]")
    print("  lead needed = one harvester-round is 2.5 Ti; examples of equal trades:")
    for h, t in ((1, 100), (1, 400), (2, 200), (3, 300)):
        print(f"    {h} harvester(s) connected {t} rounds longer = {rate * h * t:.0f} Ti collected")
    print("  ceiling per harvester over the whole match: "
          f"{rate * v('ROUNDS'):.0f} Ti; with K harvesters connected at round t (K x 2.5 x (1000 - t)):")
    print("    K\\t      30      60     100     200")
    for k in (1, 2, 3, 4, 6, 8):
        print(f"    {k}   " + "".join(f"{rate * k * (v('ROUNDS') - t):8.0f}" for t in (30, 60, 100, 200)))
    print("  denial: cutting one enemy conveyor (20 Ti, 10 bot-rounds) stops everything upstream of it until")
    print("  rebuilt (3 Ti base, one build action); destroying a harvester (30 Ti, 15 bot-rounds) frees the ore tile.")


def rush_kill_round(k, arrive, healers=0):
    """Round the core dies if k bots are spawned on rounds 0..k-1 (nothing else is bought),
    all stand next to the enemy core from round `arrive`, and each hits once per round while
    the team can pay. `healers` enemy bots heal the core every round (their Ti is not modelled).
    Passive income arrives on rounds divisible by 4 (observed, m5_rules.txt). [model]"""
    ti = v("START_TI")
    led = Ledger()
    hp = v("CORE_HP")
    bots = 0
    for r in range(v("ROUNDS")):
        if r > 0 and r % v("PASSIVE_INTERVAL") == 0:
            ti += v("PASSIVE_AMOUNT")
        if bots < k and ti >= cost("bot", led.scale):
            ti -= led.buy("bot")
            bots += 1
        if r >= arrive:
            for _ in range(min(bots, 8)):
                if ti >= v("BOT_ATTACK_COST"):
                    ti -= v("BOT_ATTACK_COST")
                    hp -= v("BOT_ATTACK_DMG")
            if hp <= 0:
                return r
            hp = min(v("CORE_HP"), hp + healers * v("HEAL_HP"))
    return None


def sec_rush():
    print("== core rush with builder bots only [model: no defence except the stated healers] ==")
    print("  rows: bots k; columns: round the bots reach the core; cell: round the core dies (- = never)")
    for healers in (0, 1, 2):
        print(f"  enemy healers on the core every round: {healers}")
        print("    k\\arrive   10    20    40    80")
        for k in (2, 3, 4, 5, 6, 8):
            cells = []
            for arrive in (10, 20, 40, 80):
                kr = rush_kill_round(k, arrive, healers)
                cells.append(f"{kr if kr is not None else '-':>5}")
            print(f"    {k}        " + " ".join(cells))
    print("  the limit is titanium (500 Ti of hits for 500 HP) as much as bot count: more bots leave less to hit with")


SECTIONS = {"constants": sec_constants, "passive": sec_passive, "bots": sec_bots,
            "payback": sec_payback, "extra_bot": sec_extra_bot, "combat": sec_combat,
            "rush": sec_rush, "tiebreak": sec_tiebreak}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--section", choices=sorted(SECTIONS), default=None)
    a = ap.parse_args()
    for name, fn in SECTIONS.items():
        if a.section in (None, name):
            fn()
            print()
