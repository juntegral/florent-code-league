"""Per-turn state hash of a .replay26 (uncompressed protobuf, schema in tools/replay/decode.py and tools/replay/schema.md).

The replay holds every state change of every turn (Update messages). Two games are the same game when every turn's
updates are the same, except BotOutput.exec_time_us (field 3), which is the measured CPU time of that unit's turn and
differs run to run even when nothing else does. The BotOutput `tled` flag and stdout are kept (a TLE or a printed line
is part of the game).

summarize(bytes) -> {"final": hex, "turns": n, "turn_hashes": [hex16 per turn, chained], "tle": {"A": n, "B": n},
                     "tb": tracebacks in bot stdout, "map": hex16}
Standard library only.
"""
import hashlib


def _varint(b, i):
    r = 0
    s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            return r, i
        s += 7


def _fields(b, lo, hi):
    """Yield (field, wiretype, value_or_(a,z), start, end) over one message."""
    i = lo
    while i < hi:
        st = i
        k, i = _varint(b, i)
        f, wt = k >> 3, k & 7
        if wt == 0:
            v, i = _varint(b, i)
            yield f, wt, v, st, i
        elif wt == 2:
            n, i = _varint(b, i)
            yield f, wt, (i, i + n), st, i + n
            i += n
        elif wt == 1:
            yield f, wt, None, st, i + 8
            i += 8
        elif wt == 5:
            yield f, wt, None, st, i + 4
            i += 4
        else:
            raise ValueError("wire type %d at %d" % (wt, st))


def summarize(b):
    team = {}           # entity id -> "A"/"B"
    tle = {"A": 0, "B": 0}
    tb = 0
    chain = hashlib.sha256()
    turn_hashes = []
    map_hash = None
    for f, wt, v, st, en in _fields(b, 0, len(b)):
        if f == 1 and wt == 2:                     # Map
            map_hash = hashlib.sha256(b[v[0]:v[1]]).hexdigest()[:16]
            for f2, wt2, v2, _, _ in _fields(b, v[0], v[1]):
                if f2 == 4 and wt2 == 2:           # CorePosition {1 id, 2 team}
                    cid, ct = 0, 0
                    for f3, wt3, v3, _, _ in _fields(b, v2[0], v2[1]):
                        if f3 == 1 and wt3 == 0:
                            cid = v3
                        elif f3 == 2 and wt3 == 0:
                            ct = v3
                    team[cid] = "B" if ct else "A"
            chain.update(b[st:en])
        elif f == 3 and wt == 2:                   # Turn {1 Update repeated}
            h = hashlib.sha256()
            for f2, wt2, v2, s2, e2 in _fields(b, v[0], v[1]):
                if f2 != 1 or wt2 != 2:
                    h.update(b[s2:e2])
                    continue
                # Update: oneof; field 9 = BotOutput {1 id, 2 stdout, 3 exec_time_us, 4 tled}
                special = False
                for f3, wt3, v3, s3, e3 in _fields(b, v2[0], v2[1]):
                    if f3 == 9 and wt3 == 2:
                        special = True
                        uid, tled = 0, 0
                        h.update(b"BO")
                        for f4, wt4, v4, s4, e4 in _fields(b, v3[0], v3[1]):
                            if f4 == 3:
                                continue
                            if f4 == 1 and wt4 == 0:
                                uid = v4
                            elif f4 == 4 and wt4 == 0:
                                tled = v4
                            elif f4 == 2 and wt4 == 2:
                                if b"Traceback" in b[v4[0]:v4[1]]:
                                    tb += 1
                            h.update(b[s4:e4])
                        if tled:
                            tle[team.get(uid, "?")] = tle.get(team.get(uid, "?"), 0) + 1
                    elif f3 == 1 and wt3 == 2:      # PlaceEntity {1 Entity {1 id, 2 team}}
                        for f4, wt4, v4, _, _ in _fields(b, v3[0], v3[1]):
                            if f4 == 1 and wt4 == 2:
                                eid, et = 0, 0
                                for f5, wt5, v5, _, _ in _fields(b, v4[0], v4[1]):
                                    if f5 == 1 and wt5 == 0:
                                        eid = v5
                                    elif f5 == 2 and wt5 == 0:
                                        et = v5
                                team[eid] = "B" if et else "A"
                if not special:
                    h.update(b[s2:e2])
            d = h.digest()
            chain.update(d)
            turn_hashes.append(chain.hexdigest()[:16])
        else:
            chain.update(b[st:en])
    return {"final": chain.hexdigest(), "turns": len(turn_hashes), "turn_hashes": turn_hashes, "tle": tle, "tb": tb,
            "map": map_hash}


def first_diff(h1, h2):
    """First turn index (0-based) whose chained hash differs, or None."""
    for i, (x, y) in enumerate(zip(h1, h2)):
        if x != y:
            return i
    if len(h1) != len(h2):
        return min(len(h1), len(h2))
    return None


if __name__ == "__main__":
    import json
    import sys
    for p in sys.argv[1:]:
        with open(p, "rb") as fh:
            s = summarize(fh.read())
        print(json.dumps({"replay": p, "final": s["final"][:16], "turns": s["turns"], "tle": s["tle"], "tb": s["tb"]}))
