"""One server game in detail (cached decode from srv.py): per 100-round window our / their placements by kind, our attacks,
stock Ti, enemy spikes alive near my ore tiles, and our harvester tile history. With a 4th argument: how each side answers
the other's spikes near its core (spike shots, builder attacks, death round, harvester rebuilds beside it).
  python3 -I detail.py GIDPREFIX MAP [RMAX] [ans]"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
GP, MAP = sys.argv[1], sys.argv[2]
RMAX = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
ANS = len(sys.argv) > 4
sys.argv = [sys.argv[0], MAP, "46"]
import srv


def answers(d, me, them, cores, rmax=1000):
    sp = {}
    for e in d["events"]:
        if e[0] > rmax:
            break
        if e[1] == "place" and e[3] == them and e[4] == "spike" and srv.cheb((e[5], e[6]), cores[me]) <= 10:
            sp[(e[5], e[6])] = {"b": e[0], "d": None, "fire": 0, "atk": 0, "hv": []}
        elif e[1] == "fire" and e[2] == me and e[3] == "spike":
            for t, s in sp.items():
                if s["d"] is None and srv.cheb(t, (e[4], e[5])) <= 1:
                    s["fire"] += 1
        elif e[1] == "attack" and e[3] == me and (e[6], e[7]) in sp and sp[(e[6], e[7])]["d"] is None:
            sp[(e[6], e[7])]["atk"] += 1
        elif e[1] == "remove" and e[3] == them and e[4] == "spike" and (e[5], e[6]) in sp:
            sp[(e[5], e[6])]["d"] = e[0]
        elif e[1] in ("place", "remove") and e[3] == me and e[4] == "harvester":
            for t, s in sp.items():
                if (s["d"] is None or s["d"] + 20 >= e[0]) and srv.cheb(t, (e[5], e[6])) <= 1:
                    s["hv"].append(("+" if e[1] == "place" else "-") + str(e[0]))
    for t, s in sorted(sp.items(), key=lambda kv: kv[1]["b"]):
        print("  spike %s d%d r%d-%s my spike shots near %d builder atk %d | my harv %s" % (
            t, srv.cheb(t, cores[me]), s["b"], s["d"], s["fire"], s["atk"], " ".join(s["hv"][:10])))


for r, p, d in srv.games():
    if not r["gid"].startswith(GP):
        continue
    us = r["seat"]
    th = "B" if us == "A" else "A"
    rd = d["rounds"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    print("== %s %s us=%s %s opp %s cores %s/%s" % (r["map"], r["gid"][:8], us, "W" if r["result"] else "L", r["opp"],
                                                   cores[us], cores[th]))
    if ANS:
        print("-- THEIR answers to OUR spikes (them=%s)" % th)
        answers(d, th, us, cores, RMAX)
        print("-- OUR answers to THEIR spikes")
        answers(d, us, th, cores, RMAX)
        break
    win = collections.defaultdict(collections.Counter)
    harvh = collections.defaultdict(list)
    spikes = {}
    for e in d["events"]:
        if e[0] > RMAX:
            break
        w = e[0] // 100
        if e[1] == "place":
            _, _, i, t, k, x, y = e[:7]
            win[(w, t)][k] += 1
            if k == "harvester" and t == us:
                harvh[(x, y)].append("+%d" % e[0])
            if k == "spike" and t == th:
                spikes[i] = [x, y, e[0], None, srv.cheb((x, y), cores[us])]
        elif e[1] == "remove":
            _, _, i, t, k, x, y = e[:7]
            win[(w, t)]["-" + k] += 1
            if k == "harvester" and t == us:
                harvh[(x, y)].append("-%d" % e[0])
            if i in spikes:
                spikes[i][3] = e[0]
        elif e[1] == "attack":
            win[(w, e[3])]["ATK"] += 1
        elif e[1] == "heal":
            win[(w, e[3])]["HEAL"] += 1
    for w in range(min(10, (RMAX + 99) // 100)):
        k = min(w * 100 + 99, len(rd) - 1)
        st = srv.team(rd[k], us)
        print(" w%d US  Ti %s stock %s units %s : %s" % (w, st.get("titanium_collected"), st.get("titanium"), st.get("units"),
                                                       dict(win[(w, us)])))
        st2 = srv.team(rd[k], th)
        print("    THEM Ti %s stock %s units %s : %s" % (st2.get("titanium_collected"), st2.get("titanium"), st2.get("units"),
                                                       dict(win[(w, th)])))
    print(" their spikes d<=12 of my core (x,y,born,died):")
    print("  " + " ".join("(%d,%d)%d-%s" % (s[0], s[1], s[2], s[3]) for s in sorted(spikes.values(), key=lambda s: s[2])
                          if s[4] <= 12))
    print(" my harvester tiles:")
    for t, h in sorted(harvh.items(), key=lambda kv: int(kv[1][0][1:])):
        print("  %s d%d %s" % (t, srv.cheb(t, cores[us]), " ".join(h[:16])))
    break
