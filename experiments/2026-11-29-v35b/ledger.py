"""v35b Ti ledger (2026-11-29): where a team's titanium goes in the first R rounds of a local replay.
Spending is rebuilt from the replay's place/remove events with the cost-scale rule of docs/florent-docs.md:1395
(cost = floor(scale * base); conveyor/splitter/barrier/mine +1%, harvester +5%, launcher/spike +10%,
builder/gunner/sentinel +20%, removed on destruction), plus builder attacks (2 Ti, doc:1016) and heals (1 Ti, R-HEAL-01).
Spikes are split by place: home (Chebyshev <= 8 from our core), counter (touching a live enemy spike, not home),
raid (nearer the enemy core), mid. Also: our Ti stock and collected at r100/200/300, connected Ti harvesters
(graphfeat, the lever) at r150 us/them; lost40 = Ti of our entities destroyed within 40 rounds of their placement.
  python3 -I experiments/2026-11-29-v35b/ledger.py REPLAY TEAM [R]"""
import json, os, sys
from collections import defaultdict
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa
import graphfeat as G  # noqa

BASE = {"builder_bot": 30, "harvester": 20, "conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "gunner": 20,
        "sentinel": 30, "launcher": 20, "spike": 20}
SC = {"builder_bot": 20, "harvester": 5, "conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "gunner": 20,
      "sentinel": 20, "launcher": 10, "spike": 10}


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def ledger(path, T, R=300):
    d = D.decode(path)
    E = "B" if T == "A" else "A"
    cores = {c["team"]: (c["x"], c["y"]) for c in [dict(team=D.team_name(c.get("team", 0)), x=D._pos(c.get("position"))[0], y=D._pos(c.get("position"))[1]) for c in D.read_replay(path).get("map", {}).get("cores", [])]} if hasattr(D, "read_replay") else {}
    alive = {}
    lab_of = {}
    born = {}
    lost = defaultdict(int)
    sc150 = None
    espk = {}
    pct = 0
    spend = defaultdict(int)
    n = defaultdict(int)
    for ev in d["events"]:
        r = ev[0]
        if r >= 150 and sc150 is None:
            sc150 = defaultdict(int)
            for j, kd in alive.items():
                sc150[lab_of[j].split(".")[0] if kd != "spike" else lab_of[j]] += SC[kd]
        if r >= R:
            break
        k = ev[1]
        if k == "place":
            _, _, i, tm, kind, x, y, hp = ev
            if kind == "core":
                continue
            if tm == E and kind == "spike":
                espk[i] = (x, y)
            if tm != T:
                continue
            cost = int(BASE[kind] * (100 + pct) // 100)
            lab = kind
            if kind == "spike":
                if cores and cheb((x, y), cores[T]) <= 8:
                    lab = "spike.home"
                elif any(cheb((x, y), p) <= 1 for p in espk.values()):
                    lab = "spike.counter"
                elif cores and cheb((x, y), cores[E]) < cheb((x, y), cores[T]):
                    lab = "spike.raid"
                else:
                    lab = "spike.mid"
            spend[lab] += cost
            n[lab] += 1
            pct += SC[kind]
            alive[i] = kind
            lab_of[i] = lab
            born[i] = (r, cost)
        elif k == "remove":
            i = ev[2]
            espk.pop(i, None)
            if i in alive:
                pct -= SC[alive.pop(i)]
                if r - born[i][0] < 40:
                    lost[lab_of[i]] += born[i][1]
        elif k == "attack" and ev[3] == T:
            spend["attack"] += 2
            n["attack"] += 1
        elif k == "heal" and ev[3] == T:
            spend["heal"] += 1
            n["heal"] += 1
    rd = d["rounds"]
    ti = {r: (rd[r][T]["titanium"], rd[r][T]["titanium_collected"]) for r in (100, 200, 300) if r < len(rd)}
    c150 = {}
    for st in G.iter_states(path):
        if st.r == 150:
            for tm in (T, E):
                gr = G.flow_graph(st, tm)
                reach = G._reach_core(gr)
                c150[tm] = sum(1 for p, kk in gr["nodes"].items() if kk == "harvester" and st.env(*p) == G.ORE_TI and p in reach)
            break
    return {"spend": dict(spend), "n": dict(n), "total": sum(spend.values()), "lost40": dict(lost), "ti": ti, "c150": [c150.get(T), c150.get(E)],
            "scale_pct_end": pct, "scale150": dict(sc150 or {}), "result": d["result"]["winner"], "turns": d["result"].get("turns")}


if __name__ == "__main__":
    R = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    L = ledger(sys.argv[1], sys.argv[2], R)
    print(json.dumps(L, sort_keys=True))
