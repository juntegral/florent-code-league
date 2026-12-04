"""Did DEF.sentsite / DEF.sentspike fire right in local replays (names <map>_<seat>_<opp>_<seed>.r26)?
DEF.sentsite r (sx,sy) vs (ex,ey): an enemy builder on (ex,ey) at r (or r-1: we act on what we saw); the spike stood
on (sx,sy) from r or r+1; its life, its strikes (fire events of our spike from that tile), the enemy builders it hit
(damage events on enemy builders on its 8 tiles in the rounds it fired), and whether an enemy sentinel that hits our core
went up within Chebyshev 2 of (ex,ey) in the 40 rounds after (then the threat was real; when it did, was it in the spike's
reach). DEF.sentspike: a sentinel of theirs on (vx,vy) that shot our core, the spike beside it (Chebyshev 1).
Per game also: enemy sentinels that shot our core, and those with a spike of ours beside them at birth.
  python3 -I check.py REPLAY..."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-04-raidroute"))
from decode import decode  # noqa: E402

src = open(os.path.join(ROOT, "experiments", "2026-12-04-raidroute", "marks.py")).read().split("tag = sys.argv[1]")[0]
exec(src)  # dl_lines  # noqa: S102


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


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


XY = re.compile(r"\((-?\d+), (-?\d+)\)")
tot = {"site": 0, "site_bot_there": 0, "site_spike_stood": 0, "site_struck": 0, "site_hit_bot": 0, "site_real": 0,
       "site_real_in_reach": 0, "spk": 0, "spk_ok": 0, "sent": 0, "sent_spiked_at_birth": 0, "sent_spiked_ever": 0,
       "site_builder_died40": 0, "core_shots": 0}
kinds = {}
for path in sys.argv[1:]:
    base = os.path.basename(path)[:-4]
    us = base.split("_")[-3]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, life, H = d["events"], d["lifetimes"], d["header"]
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    foot = {(cores[us][0] + a, cores[us][1] + b) for a in (0, 1) for b in (0, 1)}
    ebots = [l for l in life if l["team"] == th and l["kind"] == "builder_bot"]
    ospk = [l for l in life if l["team"] == us and l["kind"] == "spike"]
    shots = {}
    for e in ev:
        if e[1] == "fire" and e[2] == th and e[3] == "sentinel" and (e[6], e[7]) in foot:
            shots.setdefault((e[4], e[5]), []).append(e[0])
    sents = []
    for p, rs in shots.items():
        lf = next((l for l in life if l["team"] == th and (l["x"], l["y"]) == p and l["kind"] == "sentinel" and
                   l["born"] <= rs[0] and (l["died"] is None or l["died"] >= rs[0])), None)
        if lf:
            sents.append(lf)
    tot["core_shots"] += sum(len(v) for v in shots.values())
    for lf in sents:
        p = (lf["x"], lf["y"])
        tot["sent"] += 1
        if any(ch((s["x"], s["y"]), p) == 1 and alive(s, lf["born"]) for s in ospk):
            tot["sent_spiked_at_birth"] += 1
        if any(ch((s["x"], s["y"]), p) == 1 and s["born"] <= (lf["died"] or 10 ** 6) and
               (s["died"] is None or s["died"] > lf["born"]) for s in ospk):
            tot["sent_spiked_ever"] += 1
    marks = dl_lines(path, us, life)
    for r, ln in marks:
        if " DEF.sentsite " in ln:
            xy = [tuple(map(int, m)) for m in XY.findall(ln)]
            s, e = xy[0], xy[1]
            tot["site"] += 1
            there = any(pos_at(b, rr) == e and alive(b, rr) for b in ebots for rr in (r - 1, r))
            # what that enemy builder built in the 40 rounds after (kinds of the pieces born on its build targets)
            bb = next((b for b in ebots for rr in (r, r - 1) if pos_at(b, rr) == e and alive(b, rr)), None)
            built = []
            if bb is not None:
                for x in ev:
                    if x[1] == "build_action" and x[2] == bb["id"] and r <= x[0] <= r + 40:
                        k = next((l["kind"] for l in life if l["team"] == th and (l["x"], l["y"]) == (x[6], x[7]) and
                                  l["born"] in (x[0], x[0] + 1)), "?")
                        built.append(k)
                died = bb["died"] if bb["died"] is not None and bb["died"] <= r + 40 else None
            else:
                died = None
            for k in set(built):
                kinds[k] = kinds.get(k, 0) + 1
            tot["site_builder_died40"] += died is not None
            sp = next((x for x in ospk if (x["x"], x["y"]) == s and x["born"] in (r, r + 1)), None)
            fires = [x[0] for x in ev if x[1] == "fire" and x[2] == us and x[3] == "spike" and (x[4], x[5]) == s and
                     sp is not None and sp["born"] <= x[0]]
            hit = 0
            for b in ebots:
                for fr in fires:
                    if alive(b, fr) and ch(pos_at(b, fr), s) == 1:
                        hit += 1
            real = [l for l in sents if 0 <= l["born"] - r <= 40 and ch((l["x"], l["y"]), e) <= 2]
            inr = [l for l in real if ch((l["x"], l["y"]), s) <= 1]
            tot["site_bot_there"] += there
            tot["site_spike_stood"] += sp is not None
            tot["site_struck"] += bool(fires)
            tot["site_hit_bot"] += hit > 0
            tot["site_real"] += bool(real)
            tot["site_real_in_reach"] += bool(inr)
            print("%s r%d spike %s vs %s | bot there %s | spike stood %s life %s-%s strikes %d builder-hits %d | "
                  "sentinel on core within 2 of it in 40 rounds: %s (in spike reach %d) | it built %s, died %s" % (
                      base, r, s, e, there, sp is not None, sp and sp["born"], sp and sp["died"], len(fires), hit,
                      [((l["x"], l["y"]), l["born"]) for l in real], len(inr), built, died))
        elif " DEF.sentspike " in ln:
            xy = [tuple(map(int, m)) for m in XY.findall(ln)]
            s, v = xy[0], xy[1]
            tot["spk"] += 1
            ok = any((l["x"], l["y"]) == v and alive(l, r) for l in sents) and ch(s, v) == 1
            tot["spk_ok"] += ok
            print("%s r%d sentspike %s vs %s | sentinel on our core there %s | %s" % (base, r, s, v, ok, ln.split()[-1]))
print("sentsite: kinds the marked enemy builder built in the next 40 rounds (fires with that kind):", kinds)
print("TOTAL", tot)
