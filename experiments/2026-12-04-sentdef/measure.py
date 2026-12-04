"""Enemy sentinels that shot our core on server replays (no decision marks): per sentinel
  (a) combo: enemy heals on it (count, distinct healers, healer Chebyshev to it), spikes of theirs beside it
  (b) walk-in of the builder that built it (build_action at born / born-1): first round it was in our vision (core r2 36,
      builder r2 20, sentinel 32, gunner 13, launcher 26, spike 8), first round on our half, first round inside the
      sentinel-site box (Chebyshev <= 6 of a core tile); rounds from each to the sentinel's birth
  (c) the tile: empty ground (env 0, no ore), nothing on it in the 20 rounds before; a sentinel site (on a line to a core
      tile: orthogonal <= 5, diagonal <= 4 = r2 32, fcode SENTINEL_VISION_RADIUS_SQ / docs 1092); in our vision then
  (d) ours meanwhile (from first-visible to born): our builders' nearest Chebyshev to the tile, our attacks on that builder,
      our spikes beside the tile at birth, Ti in hand at first-visible
  python3 -I measure.py REPLAY...   (server names <opp>_<map>_<seat>.r26, local <map>_<seat>_<opp>_<seed>.r26)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

VIS = {"builder_bot": 20, "sentinel": 32, "gunner": 13, "launcher": 26, "spike": 8}


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def pos_at(lf, r):
    q = (lf["x"], lf["y"])
    for pp in lf.get("path", ()):
        if pp[0] <= r:
            q = (pp[1], pp[2])
        else:
            break
    return q


def alive(lf, r):
    return lf["born"] <= r and (lf["died"] is None or lf["died"] > r)


def site(p, foot):
    for c in foot:
        dx, dy = c[0] - p[0], c[1] - p[1]
        if (dx == 0 or dy == 0) and max(abs(dx), abs(dy)) <= 5:
            return True
        if abs(dx) == abs(dy) and abs(dx) <= 4:
            return True
    return False


rows = []
for path in sys.argv[1:]:
    base = os.path.basename(path)[:-4]
    us = base[-1] if base[-1] in "AB" else base.split("_")[-3]     # server <opp>_<map>_<seat>, local <map>_<seat>_<opp>_<seed>
    th = "B" if us == "A" else "A"
    try:
        d = decode(path, with_entities=True)
    except Exception as ex:  # noqa: BLE001
        print("!!", path, ex)
        continue
    ev, life, R, H = d["events"], d["lifetimes"], d["rounds"], d["header"]
    env = {(x, y): c for y, row in enumerate(H["rows"]) for x, c in enumerate(row)}
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    foot = {t: {(cores[t][0] + a, cores[t][1] + b) for a in (0, 1) for b in (0, 1)} for t in cores}
    cd = lambda p, t: min(ch(p, f) for f in foot[t])  # noqa: E731
    cdd = lambda p, t: min(d2(p, f) for f in foot[t])  # noqa: E731
    shots = {}
    for e in ev:
        if e[1] == "fire" and e[2] == th and e[3] == "sentinel" and (e[6], e[7]) in foot[us]:
            shots.setdefault((e[4], e[5]), []).append(e[0])
    ours = [lf for lf in life if lf["team"] == us]
    for p, rs in sorted(shots.items(), key=lambda kv: kv[1][0]):
        lf = next((l for l in life if l["team"] == th and (l["x"], l["y"]) == p and l["kind"] == "sentinel" and
                   l["born"] <= rs[0] and (l["died"] is None or l["died"] >= rs[0])), None)
        if not lf:
            continue
        b0, b1 = lf["born"], lf["died"] if lf["died"] is not None else d["result"]["turns"]
        hl = [e for e in ev if e[1] == "heal" and e[3] == th and (e[6], e[7]) == p and b0 <= e[0] <= b1]
        healers = {e[2] for e in hl}
        hch = sorted({ch((e[4], e[5]), p) for e in hl})
        espk = sum(1 for l in life if l["team"] == th and l["kind"] == "spike" and ch((l["x"], l["y"]), p) == 1 and
                   l["born"] <= rs[-1] and (l["died"] is None or l["died"] >= rs[0]))
        ba = next((e for e in ev if e[1] == "build_action" and e[3] == th and (e[6], e[7]) == p and e[0] in (b0, b0 - 1)), None)
        vis = half = box = None
        bpos = None
        dwell = None
        dmin = None
        atk = 0
        ti = None
        if ba:
            bl = next(l for l in life if l["id"] == ba[2])
            bpos = (ba[4], ba[5])
            dwell = 0
            while b0 - dwell - 1 >= bl["born"] and pos_at(bl, b0 - dwell - 1) == bpos:
                dwell += 1
            for r0 in range(max(bl["born"], b0 - 150), b0 + 1):
                q = pos_at(bl, r0)
                # each the start of the unbroken run that ends at the birth
                if cd(q, us) < cd(q, th):
                    half = r0 if half is None else half
                else:
                    half = None
                if cd(q, us) <= 6:
                    box = r0 if box is None else box
                else:
                    box = None
                seen = cdd(q, us) <= 36
                if not seen:
                    for o in ours:
                        if o["kind"] in VIS and alive(o, r0) and d2(pos_at(o, r0), q) <= VIS[o["kind"]]:
                            seen = True
                            break
                if seen:
                    vis = r0 if vis is None else vis
                else:
                    vis = None
            if vis is not None:
                ti = R[min(vis, len(R) - 1)][us]["titanium"]
                for r0 in range(vis, b0 + 1):
                    for o in ours:
                        if o["kind"] == "builder_bot" and alive(o, r0):
                            dd = ch(pos_at(o, r0), p)
                            dmin = dd if dmin is None else min(dmin, dd)
                atk = sum(1 for e in ev if e[1] == "attack" and e[3] == us and vis <= e[0] <= b0 and
                          (e[6], e[7]) == pos_at(bl, e[0]))
        prior = [l for l in life if (l["x"], l["y"]) == p and l["kind"] != "builder_bot" and l is not lf and
                 l["born"] < b0 and (l["died"] is None or l["died"] > b0 - 20)]
        ospk = sum(1 for l in ours if l["kind"] == "spike" and ch((l["x"], l["y"]), p) == 1 and alive(l, b0))
        row = dict(game=os.path.basename(os.path.dirname(path)) + "/" + base, p=p, born=b0, shots=len(rs),
                   died=lf["died"], heals=len(hl), healers=len(healers), hch=hch, espk=espk, vis=vis, half=half, box=box,
                   bstand=bpos, empty=(str(env.get(p)) == "0" and not prior), why="env%s%s" % (env.get(p), "".join(
                       " %s:%s:%s-%s" % (l["team"], l["kind"], l["born"], l["died"]) for l in prior)), site=site(p, foot[us]), dcore=cd(p, us),
                   ourmin=dmin, atk=atk, ti=ti, ospk=ospk, dwell=dwell,
                   sdc=cd(bpos, us) if bpos else None)
        rows.append(row)
        print("%(game)s %(p)s born %(born)d shots %(shots)d died %(died)s | heals %(heals)d by %(healers)d ch%(hch)s "
              "espk %(espk)d | vis %(vis)s half %(half)s box %(box)s stand %(bstand)s | empty %(empty)s %(why)s site %(site)s "
              "dcore %(dcore)d dwell %(dwell)s stand_dcore %(sdc)s | ours min ch %(ourmin)s atk %(atk)d Ti %(ti)s ospk_at_birth %(ospk)d" % row, flush=True)

n = len(rows)
if n:
    def cnt(f):
        return sum(1 for x in rows if f(x))
    print("\nsentinels on our core:", n)
    print("(a) healed at all:", cnt(lambda x: x["heals"] > 0), " healed >=5:", cnt(lambda x: x["heals"] >= 5),
          " heals total:", sum(x["heals"] for x in rows), " enemy spike beside:", cnt(lambda x: x["espk"] > 0))
    vb = [x["born"] - x["vis"] for x in rows if x["vis"] is not None]
    bb = [x["born"] - x["box"] for x in rows if x["box"] is not None]
    hb = [x["born"] - x["half"] for x in rows if x["half"] is not None]
    med = lambda v: sorted(v)[len(v) // 2] if v else None  # noqa: E731
    print("(b) builder known:", cnt(lambda x: x["bstand"] is not None), " seen before birth:", len(vb),
          " rounds seen->born median", med(vb), "min", min(vb) if vb else None, ">=3:", sum(1 for v in vb if v >= 3),
          ">=5:", sum(1 for v in vb if v >= 5), "| box->born median", med(bb), "| half->born median", med(hb))
    dw = [x["dwell"] for x in rows if x["dwell"] is not None]
    print("    rounds the builder stood on its build stand before building: median", med(dw), ">=1:",
          sum(1 for v in dw if v >= 1), ">=3:", sum(1 for v in dw if v >= 3), "| stand Chebyshev to core:",
          sorted(x["sdc"] for x in rows if x["sdc"] is not None))
    print("(c) empty ground tile:", cnt(lambda x: x["empty"]), " sentinel site (geometry):", cnt(lambda x: x["site"]),
          " Chebyshev to core:", sorted(x["dcore"] for x in rows))
    print("(d) our builder within 2 of tile before birth:", cnt(lambda x: x["ourmin"] is not None and x["ourmin"] <= 2),
          " within 5:", cnt(lambda x: x["ourmin"] is not None and x["ourmin"] <= 5), " we attacked the builder:",
          cnt(lambda x: x["atk"] > 0), " our spike beside at birth:", cnt(lambda x: x["ospk"] > 0),
          " Ti >= 20 at first sight:", cnt(lambda x: x["ti"] is not None and x["ti"] >= 20))
