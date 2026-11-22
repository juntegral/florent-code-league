"""The answer clock of turret.verify (docs/selection-argument-3.md 5.1 and 10): how many rounds an answer of ours to an
enemy turret at home needs, by the rules, to remove it when nobody heals it. An answer that has not removed it (or made
its HP drop) within that many rounds has failed, and the next rung of the ladder opens: gunner -> spike -> a second spike
on the far side; two spikes are the end (5.1 item 2).

Every number is a rule (docs/florent-docs.md "Entity stats", rules/register.jsonl), none a game result:
  MAX_HP          gunner 25, sentinel 40, launcher 30, spike 40 (doc:1370)
  GUN_DMG 7       a gunner shot does 7, one shot a round (doc:1080, reload 1)
  SPIKE_DMG 12    a spike strike does 12 to every enemy on its 8 neighbours, every 4 rounds (doc:1119, R-SPK-01)
  gun clock       ceil(max HP / 7) + 1: sentinel and spike 7, launcher 6, gunner 5 rounds; the 1 is the round the gunner is
                  built in, when it cannot act yet (R-ACT-01)
  spike clock     4 * (ceil(max HP / 12) - 1) + 2: sentinel and spike 14, gunner and launcher 10 rounds; the first strike
                  is the round after the build (probe D1-01), the last 1 is the round lag of seeing the removal
  heal            +4 HP on one orthogonal tile a round (R-HEAL-01): with h healers the gunner's net is 7 - 4h, so h >= 2
                  enemy builders on the target's orthogonal neighbours means a gunner can never remove it (HEALERS_NO_GUN)
  stop            a second spike on the far side covers every orthogonal stand tile of the target (thresholds3.txt:18):
                  MAX_SPIKES = 2."""
from fcode import EntityType

MAX_HP = {EntityType.GUNNER: 25, EntityType.SENTINEL: 40, EntityType.LAUNCHER: 30, EntityType.SPIKE: 40}
GUN_DMG = 7
SPIKE_DMG = 12
SPIKE_RELOAD = 4
MAX_SPIKES = 2
HEALERS_NO_GUN = 2
D4 = ((0, -1), (1, 0), (0, 1), (-1, 0))


def _ceil(a, b):
    return -(-a // b)


def gun_clock(et):
    return _ceil(MAX_HP.get(et, 40), GUN_DMG) + 1


def spike_clock(et):
    return SPIKE_RELOAD * (_ceil(MAX_HP.get(et, 40), SPIKE_DMG) - 1) + 2


def cheb1(W, a, b):
    return a != b and abs(a % W - b % W) <= 1 and abs(a // W - b // W) <= 1


def stand_tiles(W, H, t):
    """The target's orthogonal neighbours: the tiles an enemy healer of it must stand on (R-HEAL-01)."""
    x = t % W
    y = t // W
    return [(y + dy) * W + x + dx for dx, dy in D4 if 0 <= x + dx < W and 0 <= y + dy < H]


def second_score(W, H, t, first, spot):
    """Orthogonal stand tiles of target t that the first spike neither holds nor reaches and that spot holds or
    reaches (5.1 item 4)."""
    n = 0
    for o in stand_tiles(W, H, t):
        if o == first or cheb1(W, o, first):
            continue
        if o == spot or cheb1(W, o, spot):
            n += 1
    return n
