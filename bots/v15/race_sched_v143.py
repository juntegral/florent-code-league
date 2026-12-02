"""v143w sognefjord seat A order (docs/build-v143-sognefjord-a-fable-2026-12-02.md): the v140 order with the two walls
beside the core-side harvesters moved to the front. Builder 0 stands on (7,12) after its r7 mine (8,12); it walls (7,11)
from there at r8 and (7,12) from (6,12) at r10 (v140: (7,12) r20 from (7,13), (7,11) r32 from (7,10); Fable Maximus'
r0 builder spikes (7,11) at r23-25 in every server and puppet game since v92). (7,11) / (7,12) are the only empty
tiles within spike reach of the harvesters (6,11) / (6,12) that my line does not use. Every later op of both order
builders runs 2 rounds later (builder 0 spends rounds 8 and 10 on the walls). Played only on a seat whose MAPCFG set
has race.alt "v143w". Marks: the order's src "v143w ..." in "race ..." and "race-alt v143w sognefjord core r0"."""
from race_sched_v140 import SCHEDS_V140


def _shift(ops, d, frm):
    return [(o[0], o[1] + d) + tuple(o[2:]) if o[1] >= frm else o for o in ops]


def _seat_a(s):
    s = dict(s, ops=dict(s["ops"]), alt="v143w", src="v143w walls (7,11) r8 (7,12) r10 on " + s["src"])
    o0 = s["ops"][0]
    assert o0[5] == ("b", 7, "mine", 8, 12, None) and o0[6] == ("m", 8, 6, 12)
    rest = [o for o in o0[6:] if not (o[0] == "b" and o[2] == "barrier" and (o[3], o[4]) in ((7, 11), (7, 12)))]
    assert len(rest) == len(o0[6:]) - 2
    s["ops"][0] = o0[:6] + [("b", 8, "barrier", 7, 11, None), ("m", 9, 6, 12), ("b", 10, "barrier", 7, 12, None)] + \
        _shift(rest[1:], 2, 0)
    s["ops"][1] = _shift(s["ops"][1], 2, 9)
    return s


SCHEDS_V143W = {"sognefjord": {(2, 11): _seat_a(SCHEDS_V140["sognefjord"][(2, 11)])}}
