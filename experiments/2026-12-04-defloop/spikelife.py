"""Enemy spikes on our half: how long each lived, what it killed, who healed it, what we did against it.
  python3 -I spikelife.py REPLAY...   (seat: server files <opp>_<map>_<seat>.r26, local <map>_<seat>_<opp>_<seed>.r26)"""
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def seat_of(p):
    b = os.path.basename(p)[:-4].split("_")
    return b[-1] if b[-1] in ("A", "B") else b[-3]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def analyse(p):
    us = seat_of(p)
    d = decode(p, with_entities=True)
    them = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    life = d["lifetimes"]
    end = len(d["rounds"])
    rows = []
    ev = d["events"]
    for s in life:
        if s["team"] != them or s["kind"] != "spike":
            continue
        pos = (s["x"], s["y"])
        if cheb(pos, cores[us]) > cheb(pos, cores[them]):
            continue
        b, dd = s["born"], s["died"] if s["died"] is not None else end
        dmg = heals = attacks = 0
        healers = set()
        for e in ev:
            if e[0] < b or e[0] > dd:
                continue
            if e[1] == "damage" and e[3] == us and e[4] != "builder_bot" and cheb((e[5], e[6]), pos) == 1:
                dmg += 1
            if e[1] == "heal" and e[3] == them and (e[6], e[7]) == pos:
                heals += 1
                healers.add(e[2])
            if e[1] == "attack" and e[3] == us and (e[6], e[7]) == pos:
                attacks += 1
        ours_near = [l for l in life if l["team"] == us and l["kind"] not in ("builder_bot", "core")
                     and cheb((l["x"], l["y"]), pos) == 1]
        built_in = [l for l in ours_near if b <= l["born"] < dd]
        killed = [l for l in ours_near if l["died"] is not None and b <= l["died"] <= dd
                  and l["kind"] in ("conveyor", "harvester", "bridge", "splitter")]
        cspk = [l for l in ours_near if l["kind"] == "spike" and l["born"] < dd and (l["died"] is None or l["died"] > b)]
        rows.append(dict(pos=pos, born=b, died=s["died"], life=dd - b, dcore=cheb(pos, cores[us]), dmg=dmg, heals=heals,
                         healers=len(healers), attacks=attacks, built_in=len(built_in),
                         built_in_kinds=collections.Counter(l["kind"] for l in built_in), killed=len(killed),
                         counterspikes=len(cspk)))
    return d, rows


def main():
    tot = collections.Counter()
    for p in sys.argv[1:]:
        d, rows = analyse(p)
        us = seat_of(p)
        tc = [d["rounds"][r][us]["titanium_collected"] for r in (200, 500) if r < len(d["rounds"])]
        rows.sort(key=lambda r: -r["killed"])
        print("%s us=%s Ti@200/500=%s winner=%s spikes_on_our_half=%d" % (
            os.path.basename(p), us, tc, d["result"].get("winner"), len(rows)))
        for r in rows:
            tot["spikes"] += 1
            tot["killing"] += r["killed"] > 0
            tot["killed"] += r["killed"]
            tot["built_in"] += r["built_in"]
            tot["attacked"] += r["attacks"] > 0
            tot["healed"] += r["heals"] > 0
            tot["cspk"] += r["counterspikes"] > 0
        for r in rows[:6]:
            print("   %s b%d d%s life%d dcore%d ourdmg%d killed%d built_in%d %s heals%d/%d attacks%d cspk%d" % (
                r["pos"], r["born"], r["died"], r["life"], r["dcore"], r["dmg"], r["killed"], r["built_in"],
                dict(r["built_in_kinds"]), r["heals"], r["healers"], r["attacks"], r["counterspikes"]))
    print("TOTAL", dict(tot))


main()
