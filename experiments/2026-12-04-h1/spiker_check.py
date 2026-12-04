"""H1 check on local replays (run_set.py OUT_DIR, names <map>_<seat>_<opp>_<seed>.r26; our team = seat).
  python3 -I spiker_check.py OUT_DIR [--marks]
Per game: enemy builders that placed 2+ spikes (true builder: the build_action on the spike's tile in its place round),
their spikes, our pieces those spikes killed (a spike fire on a tile in the round our piece there was removed), damage
they took, and deaths. With --marks (H1 bot only):
  DEF.spiker  marks (deduped by builder id + spike tile): ok = an enemy spike was placed on that tile in the 3 rounds up
              to the mark and the named enemy builder stood orthogonally next to it in the place round; exact = it is
              also the builder whose build_action placed it.
  DEF.bot_spike spiker=1: the answer spike (our spike placed on that tile within 1 round of the mark); hit = the enemy
              builder at the 'vs' tile in the mark round took damage while Chebyshev 1 from the answer spike during its
              life; died = that builder was removed by the end (each builder counted once)."""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

TUP = re.compile(r"\((-?\d+), (-?\d+)\)")


def posat(lf, r):
    x, y = lf["x"], lf["y"]
    for rr, px, py in lf.get("path", []):
        if rr > r:
            break
        x, y = px, py
    return x, y


def one(p, marks):
    name = os.path.basename(p)[:-4]
    T = name.split("_")[1]
    E = "B" if T == "A" else "A"
    d = decode.decode(p, with_entities=True)
    ev = d["events"]
    life = {lf["id"]: lf for lf in d["lifetimes"]}
    ba = {(e[0], e[6], e[7]): e[2] for e in ev if e[1] == "build_action" and e[3] == E}
    eplace = collections.defaultdict(list)       # tile -> [(round, builder id)]
    by = collections.defaultdict(list)
    for e in ev:
        if e[1] == "place" and e[3] == E and e[4] == "spike":
            b = ba.get((e[0], e[5], e[6]))
            eplace[(e[5], e[6])].append((e[0], b))
            by[b].append((e[0], e[5], e[6]))
    rem = collections.defaultdict(set)
    for e in ev:
        if e[1] == "remove" and e[3] == T:
            rem[(e[5], e[6])].add(e[0])
    sfire = collections.defaultdict(list)
    for e in ev:
        if e[1] == "fire" and e[2] == E and e[3] == "spike":
            sfire[(e[4], e[5])].append((e[0], e[6], e[7]))
    dmg = collections.Counter()
    dmgev = collections.defaultdict(list)
    dead = {}
    for e in ev:
        if e[1] == "damage" and e[3] == E and e[4] == "builder_bot":
            dmg[e[2]] += abs(e[7])
            dmgev[e[2]].append(e[0])
        if e[1] == "remove" and e[3] == E and e[4] == "builder_bot":
            dead[e[2]] = e[0]
    rows = []
    for b, l in by.items():
        if b is None or len(l) < 2:
            continue
        k = sum(1 for (r0, x, y) in l for (r, tx, ty) in sfire.get((x, y), []) if r >= r0 and r in rem.get((tx, ty), ()))
        rows.append((b, len(l), k, dmg[b], b in dead))
    out = {"name": name, "W": d["result"]["winner"] == T, "raiders": rows}
    if not marks:
        return out
    ov = decode.overlays(p)
    spk, ans = {}, []
    for r, uid, text in ov["stdout"]:
        if ov["team"].get(uid) != T:
            continue
        for line in text.splitlines():
            if not line.startswith("DL "):
                continue
            f = line.split()
            tag, rr = f[3], int(f[1])
            if tag == "DEF.spiker":
                tt = TUP.findall(line)
                key = (int(f[5]), tuple(map(int, tt[1])))
                if key not in spk:
                    spk[key] = (rr, tuple(map(int, tt[0])))
            elif tag == "DEF.bot_spike" and "spiker=1" in line:
                tt = TUP.findall(line)
                ans.append((rr, tuple(map(int, tt[0])), tuple(map(int, tt[1]))))
    ok = exact = 0
    for (bid, st), (rr, bt) in spk.items():
        pl = [(r0, b) for (r0, b) in eplace.get(st, []) if rr - 3 <= r0 <= rr]
        lf = life.get(bid)
        if not pl or lf is None:
            continue
        r0, b = pl[-1]
        bx, by_ = posat(lf, r0)
        if abs(bx - st[0]) + abs(by_ - st[1]) == 1:
            ok += 1
            exact += b == bid
    ours = collections.defaultdict(list)          # our spike tile -> [(born, died)]
    for lf in d["lifetimes"]:
        if lf["team"] == T and lf["kind"] == "spike":
            ours[(lf["x"], lf["y"])].append((lf["born"], lf["died"] or 10 ** 6))
    hit = died = 0
    seen_b = set()
    for (rr, st, vs) in ans:
        sp = [(b0, b1) for (b0, b1) in ours.get(st, []) if rr - 1 <= b0 <= rr + 1]
        tgt = [i for i, lf in life.items() if lf["team"] == E and lf["kind"] == "builder_bot" and
               lf["born"] <= rr and (lf["died"] is None or lf["died"] >= rr) and posat(lf, rr) == vs]
        if not tgt:
            continue
        b = tgt[0]
        if sp:
            b0, b1 = sp[0]
            lf = life[b]
            if any(b0 <= r <= b1 and max(abs(posat(lf, r)[0] - st[0]), abs(posat(lf, r)[1] - st[1])) <= 1
                   for r in dmgev.get(b, [])):
                hit += 1
        if b not in seen_b:
            seen_b.add(b)
            died += b in dead
    out.update(spk=len(spk), ok=ok, exact=exact, ans=len(ans), hit=hit, ansb=len(seen_b), died=died)
    return out


if __name__ == "__main__":
    marks = "--marks" in sys.argv
    tot = collections.Counter()
    for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.r26"))):
        o = one(p, marks)
        rs = o["raiders"]
        tot["games"] += 1
        tot["raiders"] += len(rs)
        tot["raider_spikes"] += sum(x[1] for x in rs)
        tot["raider_kills"] += sum(x[2] for x in rs)
        tot["raider_dmg"] += sum(x[3] for x in rs)
        tot["raider_dead"] += sum(x[4] for x in rs)
        extra = ""
        if marks:
            for k in ("spk", "ok", "exact", "ans", "hit", "ansb", "died"):
                tot[k] += o[k]
            extra = " spiker_marks=%d ok=%d exact=%d answers=%d hit=%d answered_builders=%d died=%d" % (
                o["spk"], o["ok"], o["exact"], o["ans"], o["hit"], o["ansb"], o["died"])
        print("%s %s raiders(2+)=%d spikes=%d kills=%d dmg=%d dead=%d%s" % (
            o["name"], "W" if o["W"] else "L", len(rs), sum(x[1] for x in rs), sum(x[2] for x in rs),
            sum(x[3] for x in rs), sum(x[4] for x in rs), extra))
    print("TOTAL " + " ".join("%s=%d" % kv for kv in sorted(tot.items())))
