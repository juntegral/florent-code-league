"""v101 diagnosis: why the ring arm loses where the base wins (hallands seat B, v RUSHT / the mirror).
Per replay: result; every STEP rounds our / their Ti stock, Ti collected, harvesters, builders, turrets, core hp, enemy
units within r2 R2 of my core; our buildings within Chebyshev 4 of my core block (born / died); enemy buildings within
Chebyshev 6 of my core block (first 30); our land.* / race marks (first 40); who hit my core (first damage rounds).
  python3 -I diag101.py REPLAY US [STEP]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

p, us = sys.argv[1], sys.argv[2]
STEP = int(sys.argv[3]) if len(sys.argv) > 3 else 25
R2 = 50
th = "B" if us == "A" else "A"
d = decode.decode(p, with_entities=True)
lt = d["lifetimes"]
print(os.path.basename(p), {k: d["result"][k] for k in ("winner", "win_condition", "turns")})
core = [L for L in lt if L["team"] == us and L["kind"] == "core"][0]
cx, cy = core["x"], core["y"]


def cheb(x, y):
    return max(max(cx - x, 0, x - (cx + 1)), max(cy - y, 0, y - (cy + 1)))


# enemy units near my core per round, from builder paths is not in lifetimes; use damage / place events instead
print("round | us Ti stock / coll / harv / bots / turrets / core_hp | them Ti stock / coll / harv / bots")
for row in d["rounds"]:
    if row["r"] % STEP and row["r"] != len(d["rounds"]) - 1:
        continue
    a, b = row[us], row[th]
    ka, kb = a["kinds"], b["kinds"]
    tur = sum(v for k, v in ka.items() if k in ("spike", "sentinel", "gunner", "mine"))
    print("r%-4d | %5d %6d %2d %2d %2d %3d | %5d %6d %2d %2d" % (
        row["r"], a["titanium"], a["titanium_collected"], ka.get("harvester", 0), ka.get("builder_bot", 0), tur,
        a["core_hp"], b["titanium"], b["titanium_collected"], kb.get("harvester", 0), kb.get("builder_bot", 0)))
print("our buildings within Chebyshev 4 of my core (born<=300):")
for L in sorted(lt, key=lambda L: L["born"]):
    if L["team"] == us and L["kind"] not in ("core", "builder_bot") and cheb(L["x"], L["y"]) <= 4 and L["born"] <= 300:
        print("   r%-4d %-10s (%2d,%2d) cheb %d died %s" % (L["born"], L["kind"], L["x"], L["y"], cheb(L["x"], L["y"]), L["died"]))
print("enemy buildings within Chebyshev 6 of my core:")
n = 0
for L in sorted(lt, key=lambda L: L["born"]):
    if L["team"] == th and L["kind"] not in ("core", "builder_bot") and cheb(L["x"], L["y"]) <= 6:
        print("   r%-4d %-10s (%2d,%2d) cheb %d died %s" % (L["born"], L["kind"], L["x"], L["y"], cheb(L["x"], L["y"]), L["died"]))
        n += 1
        if n >= 30:
            break
print("enemy builder bots: first round within Chebyshev 6 of my core (from the lifetimes' path when present):")
for L in lt:
    if L["team"] == th and L["kind"] == "builder_bot":
        path = L.get("path") or []
        for q in path:
            if len(q) >= 3 and cheb(q[1], q[2]) <= 6:
                print("   id %d born r%d near r%d at (%d,%d)" % (L["id"], L["born"], q[0], q[1], q[2]))
                break
ov = decode.overlays(p)
k = 0
print("our marks (land.*, race):")
for r0, uid, txt in ov["stdout"]:
    if ov["team"].get(uid) != us:
        continue
    for ln in txt.splitlines():
        if ln.startswith(("DL land.", "DL race")):
            print("   r%-4d id%-5d %s" % (r0, uid, ln[:110]))
            k += 1
    if k >= 40:
        break
print("hits on my core (first 12 rounds with damage):")
hit = {}
for e in d["events"]:
    if e[1] == "damage" and e[3] == us and e[4] == "core":
        hit.setdefault(e[0], 0)
        hit[e[0]] += e[7]
for r0 in sorted(hit)[:12]:
    print("   r%d dmg %d" % (r0, hit[r0]))
src = {}
for e in d["events"]:
    if e[1] == "fire" and e[2] == th and len(e) >= 8 and cheb(e[6], e[7]) == 0:
        src.setdefault((e[3], e[4], e[5]), []).append(e[0])
print("enemy shooters at my core block: ", {k: (v[0], v[-1], len(v)) for k, v in src.items()})
