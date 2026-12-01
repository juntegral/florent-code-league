"""v123 tjorn seat B order (docs/build-v123-tjorn-b-landing-mine-2026-12-01.md): the v70 hand order (race_sched_v70:
builder 0 lays the line (17,15)N <- (16,15)E <- (15,15)E <- (14,15)E <- (13,15)E and the harvesters (12,15) / (13,16))
with one mine on Fable Maximus' r4 landing tile (13,15), laid by builder 0 at r4 from (14,15) before the conveyors
(16,15) / (15,15). Played only on a seat whose MAPCFG set has race.alt "v123" (race_sched.seat_for_cfg).

Why: Fable's r0 builder builds a launcher (4,11) r1, is thrown to (7,15) r2, builds a launcher (8,15) r3 and is thrown
onto (13,15) at r4 in all 3 server games since our v87 (84f3bfa3 g5, 65e7ca72 g3, 79e836eb g3; experiments/
2026-12-01-fable-o1-losses/landscan.py). That one builder then spikes (15,14) r9 (my line (14..16,15)), (16,16) r13,
(14,16) r16, walls my core ring with barriers r37-r77 and builds the sentinels (20,10) r84, (18,17) r95, (17,10) r108:
my titanium collected stays 0 and the core dies at r132 (3 of 3). A mine is hidden from the other team and a builder
thrown onto it takes 40 = a builder's HP (docs/florent-docs.md Mine: "being thrown onto it by a Launcher").
Turn order is spawn order (docs/florent-docs.md), so my builder 0 (spawned r0) lays the mine at r4 before Fable's r3
launcher throws in that round. The tile is on my own line: at r9 builder 0 destroys the mine if it still stands (no
throw came) and lays the conveyor (13,15) from (13,16) at r12 as before; harvesters come 3 rounds later (r14 / r15).
Marks: the order's src "v123 ..." in "race tjorn core r0 src=..." and "race-alt v123 ..." (race_sched)."""
from race_sched_v70 import SCHEDS_V70


def _seat_b(s):
    s = dict(s, ops=dict(s["ops"]), alt="v123", src="v123 mine (13,15) r4 on " + s["src"])
    o0 = s["ops"][0]
    assert s["spawns"][0] == (0, 16, 15) and o0[0] == ("b", 1, "conveyor", 17, 15, "north") and \
        o0[2] == ("b", 3, "conveyor", 16, 15, "east") and o0[11] == ("b", 12, "harvester", 13, 16, None)
    s["ops"][0] = [("b", 1, "conveyor", 17, 15, "north"), ("m", 2, 15, 15), ("m", 3, 14, 15),
                   ("b", 4, "mine", 13, 15, None),
                   ("m", 5, 15, 15), ("b", 6, "conveyor", 16, 15, "east"), ("m", 7, 14, 15),
                   ("b", 8, "conveyor", 15, 15, "east"), ("d", 9, 13, 15), ("m", 9, 13, 15),
                   ("b", 10, "conveyor", 14, 15, "east"), ("m", 11, 13, 16), ("b", 12, "conveyor", 13, 15, "east"),
                   ("m", 13, 12, 16), ("b", 14, "harvester", 12, 15, None), ("b", 15, "harvester", 13, 16, None)]
    return s


SCHEDS_V123 = {"tjorn": {(17, 13): _seat_b(SCHEDS_V70["tjorn"][(17, 13)])}}
