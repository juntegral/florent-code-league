"""The answer clocks (docs/selection-argument-3.md 5.1 and 10): how many rounds an answer of ours to an enemy turret at
home needs, by the rules, to remove it when nobody heals it: the gun clock (turret.py: the sentinel's re-measure) and
the spike clock (dec_line: the duel's clock). The ladder gunner -> spike -> second spike of the removed switch
turret.verify (docs/cleanup-r1-2026-11-26.md) is gone with it.

Every number is a rule (docs/florent-docs.md "Entity stats", rules/register.jsonl), none a game result:
  MAX_HP          gunner 25, sentinel 40, launcher 30, spike 40 (doc:1370)
  GUN_DMG 7       a gunner shot does 7, one shot a round (doc:1080, reload 1)
  SPIKE_DMG 12    a spike strike does 12 to every enemy on its 8 neighbours, every 4 rounds (doc:1119, R-SPK-01)
  gun clock       ceil(max HP / 7) + 1: sentinel and spike 7, launcher 6, gunner 5 rounds; the 1 is the round the gunner is
                  built in, when it cannot act yet (R-ACT-01)
  spike clock     4 * (ceil(max HP / 12) - 1) + 2: sentinel and spike 14, gunner and launcher 10 rounds; the first strike
                  is the round after the build (probe D1-01), the last 1 is the round lag of seeing the removal"""
from params import GUN_DMG, MAX_HP, SPIKE_DMG, SPIKE_RELOAD


def _ceil(a, b):
    return -(-a // b)


def gun_clock(et):
    return _ceil(MAX_HP.get(et, 40), GUN_DMG) + 1


def spike_clock(et):
    return SPIKE_RELOAD * (_ceil(MAX_HP.get(et, 40), SPIKE_DMG) - 1) + 2
