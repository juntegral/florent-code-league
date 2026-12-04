"""H2 / H4 mark checks over a local set (run_set.py OUT_DIR): python3 -I volt_check.py SET_DIR [SET_DIR_BASE]
Per game (our seat from the file name <map>_<A|B>_<opp>_<seed>.r26):
  - RAID.volt marks: is the named tile an enemy Voltium harvester standing at that round (replay entities)?
  - enemy Voltium harvesters: built, removed (broken), removed within 40 rounds after a RAID.volt naming them;
  - the round of the enemy's first sentinel shot (fire_turret from an enemy sentinel);
  - ECON.voltdeny: the tile is Voltium (map env 4) and nearer the enemy core than ours (core_d2 as bots/v16/mem.py);
    map Voltium tile count.
With a second SET_DIR (the HEAD set) the first-sentinel-shot rounds of the same games are compared."""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402


def core_d2(x, y, c):
    dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
    dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
    return dx * dx + dy * dy


def pos(p):
    p = p or {}
    return (p.get("x", 0), p.get("y", 0))


def one(path):
    seat = os.path.basename(path).split("_")[-3]
    us = 0 if seat == "A" else 1
    rp = decode.read_replay(path)
    mp = rp["map"]
    rows = mp.get("rows", [])
    env = {}
    for y, row in enumerate(rows):
        for x, e in enumerate(row.get("tiles", [])):
            env[(x, y)] = e
    nvolt = sum(1 for v in env.values() if v == 4)
    cores = {}
    for c in mp.get("cores", []):
        cores[c.get("team", 0)] = pos(c.get("position"))
    mine, theirs = cores[us], cores[1 - us]
    ent = {}                        # id -> [team, kind, tile, placed, removed]
    at = {}                         # tile -> id standing
    vh = []                         # enemy Voltium harvesters
    first_shot = None
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = decode._kind_of(e)
                t = pos(e.get("position"))
                rec = [e.get("team", 0), k, t, r, None]
                ent[e.get("id", 0)] = rec
                at[t] = e.get("id", 0)
                if k == "harvester" and rec[0] != us and env.get(t) == 4:
                    vh.append(rec)
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                if i in ent:
                    ent[i][4] = r
                    if at.get(ent[i][2]) == i:
                        del at[ent[i][2]]
            elif "fire_turret" in u and first_shot is None:
                f = pos(u["fire_turret"].get("from"))
                i = at.get(f)
                if i is not None and ent[i][1] == "sentinel" and ent[i][0] != us:
                    first_shot = r
    ov = decode.overlays(path)
    marks = []
    for r, uid, text in ov["stdout"]:
        if ov["team"].get(uid) != ("A" if us == 0 else "B"):
            continue
        for line in text.splitlines():
            p = line.split()
            if len(p) > 3 and p[0] == "DL" and p[3] in ("RAID.volt", "ECON.voltdeny", "RAID.voltbar"):
                xy = line.split("(")[1].split(")")[0].split(",")
                marks.append((int(p[1]), p[3], (int(xy[0]), int(xy[1])), line))
    out = {"name": os.path.basename(path)[:-4], "nvolt": nvolt, "first_shot": first_shot, "rv": 0, "rv_ok": 0,
           "rv_moved": 0, "vd": 0, "vd_ok": 0, "vh": len(vh), "vh_broken": 0, "vh_broken_after_rv": 0,
           "voltbar": 0, "vb_ok": 0, "why": {}}
    rv_tiles = {}
    for (r, tag, t, line) in marks:
        if tag == "RAID.volt" and "bar=" in line:
            out["why"]["bar"] = out["why"].get("bar", 0) + 1   # cover 1: barriers instead of the spike
        elif tag == "RAID.volt":
            out["rv"] += 1
            if "moved=1" in line:
                out["rv_moved"] += 1
            ok = any(h[2] == t and h[3] <= r and (h[4] is None or h[4] >= r) for h in vh)
            out["rv_ok"] += ok
            w = line.split("why=")[1].split()[0]
            out["why"][w] = out["why"].get(w, 0) + 1
            rv_tiles.setdefault(t, []).append(r)
        elif tag == "ECON.voltdeny":
            out["vd"] += 1
            out["vd_ok"] += env.get(t) == 4 and core_d2(t[0], t[1], theirs) < core_d2(t[0], t[1], mine)
        else:
            # RAID.voltbar: the barrier stands on the Voltium tile of an enemy harvester removed before it, or next to it
            out["voltbar"] += 1
            hx = tuple(int(v) for v in line.split("harv=")[1].split()[0].split(","))
            gone = any(h[2] == hx and h[4] is not None and h[4] <= r for h in vh)
            near = abs(hx[0] - t[0]) + abs(hx[1] - t[1]) <= 1
            out["vb_ok"] += gone and near and env.get(hx) == 4
    n_turns = len(rp.get("turns", []))
    for h in vh:
        if h[4] is not None and h[4] < n_turns - 1:
            out["vh_broken"] += 1
            if any(h[4] - 40 <= rr <= h[4] for rr in rv_tiles.get(h[2], [])):
                out["vh_broken_after_rv"] += 1
    return out


def main():
    sets = sys.argv[1:]
    res = []
    for d in sets:
        rows = {}
        for p in sorted(glob.glob(os.path.join(d, "*.r26"))):
            js = p[:-4] + ".json"
            if not os.path.exists(js) or os.path.getsize(js) == 0:
                continue                  # a game still running
            rows[os.path.basename(p)] = one(p)
        res.append(rows)
    a = res[0]
    tot = {}
    print("game nvolt rv rv_ok moved why vh vh_broken broken_after_rv voltbar voltbar_ok vd vd_ok first_shot" +
          (" first_shot_base" if len(res) > 1 else ""))
    for k, o in a.items():
        b = res[1].get(k) if len(res) > 1 else None
        print(o["name"], o["nvolt"], o["rv"], o["rv_ok"], o["rv_moved"],
              ",".join("%s%d" % kv for kv in sorted(o["why"].items())) or "-", o["vh"], o["vh_broken"],
              o["vh_broken_after_rv"], o["voltbar"], o["vb_ok"], o["vd"], o["vd_ok"], o["first_shot"],
              (b["first_shot"] if b else "") if len(res) > 1 else "")
        for f in ("rv", "rv_ok", "rv_moved", "vh", "vh_broken", "vh_broken_after_rv", "voltbar", "vb_ok", "vd", "vd_ok"):
            tot[f] = tot.get(f, 0) + o[f]
    print("TOTAL", " ".join("%s=%d" % kv for kv in tot.items()))
    if len(res) > 1:
        b = res[1]
        tot_b = {"vh": 0, "vh_broken": 0}
        for kb, o in b.items():
            if kb not in a:
                continue                  # the same games only
            tot_b["vh"] += o["vh"]
            tot_b["vh_broken"] += o["vh_broken"]
        print("BASE", " ".join("%s=%d" % kv for kv in tot_b.items()))
        later = earlier = same = gone = came = 0
        for k, o in a.items():
            if k not in b:
                continue
            x, y = o["first_shot"], b[k]["first_shot"]
            if x is None and y is None:
                continue
            if x is None:
                gone += 1
            elif y is None:
                came += 1
            elif x > y:
                later += 1
            elif x < y:
                earlier += 1
            else:
                same += 1
        print("FIRST_SHOT vs base: later=%d earlier=%d same=%d none_now=%d new_now=%d" % (later, earlier, same, gone,
                                                                                         came))


if __name__ == "__main__":
    main()
