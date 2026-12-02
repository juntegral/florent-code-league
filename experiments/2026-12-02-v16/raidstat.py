"""Raid facts per game (v16 raid domain): our raid spikes (DL RAID.spike), how long each lived, enemy pieces removed on
its 8 tiles while it stood, the raider's death round.
  python3 -I experiments/2026-12-02-v16/raidstat.py OUT_DIR [GLOB]
One line per game, then sums. Our team = the seat in the file name (MAP_SEAT_OPP_SEED)."""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

out = sys.argv[1]
pat = sys.argv[2] if len(sys.argv) > 2 else "*.r26"
res = {}
for ln in open(os.path.join(out, "results.txt")):
    f = ln.split()
    if f:
        res[f[0]] = f[1]
tot = {"games": 0, "fired": 0, "w_fired": 0, "spikes": 0, "kills_h": 0, "kills_c": 0, "life": 0, "raider_dead": 0}
for rp in sorted(glob.glob(os.path.join(out, pat))):
    name = os.path.basename(rp)[:-4]
    seat = name.split("_")[-3]
    them = "B" if seat == "A" else "A"
    d = decode.decode(rp)
    ov = decode.overlays(rp)
    spikes = []
    raider = None
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
            continue
        for ln in text.splitlines():
            p = ln.split()
            if len(p) > 6 and p[0] == "DL" and p[3] == "RAID.spike":
                x, y = int(p[5].strip("(,")), int(p[6].strip(")"))
                spikes.append((int(p[1]), x, y))
                raider = int(p[2])
    ev = d["events"]
    life = []
    kh = kc = 0
    for (r0, x, y) in spikes:
        end = d["result"]["turns"]
        for e in ev:
            if e[0] >= r0 and e[1] == "remove" and e[3] == seat and e[4] == "spike" and e[5] == x and e[6] == y:
                end = e[0]
                break
        life.append(end - r0)
        for e in ev:
            if r0 <= e[0] <= end and e[1] == "remove" and e[3] == them and max(abs(e[5] - x), abs(e[6] - y)) == 1:
                if e[4] == "harvester":
                    kh += 1
                elif e[4] in ("conveyor", "splitter"):
                    kc += 1
    died = "-"
    for e in ev:
        if e[1] == "remove" and e[4] == "builder_bot" and raider is not None and e[2] == raider:
            died = e[0]
    tot["games"] += 1
    if spikes:
        tot["fired"] += 1
        tot["w_fired"] += res.get(name) == "W"
    tot["spikes"] += len(spikes)
    tot["kills_h"] += kh
    tot["kills_c"] += kc
    tot["life"] += sum(life)
    tot["raider_dead"] += died != "-"
    print("%-34s %s spikes=%d first=%s life=%s kill_h=%d kill_c=%d raider_died=%s" % (
        name, res.get(name, "?"), len(spikes), spikes[0][0] if spikes else "-", ",".join(map(str, life)) or "-", kh, kc,
        died))
print("SUM", " ".join("%s=%d" % kv for kv in tot.items()))
