"""v104: how often do enemies heal their buildings in our half, per map and our seat (server games, v66+ vs the opponents
in TOP, replays in the scout cache R). Used to choose where the healer-first branch can matter (docs/build-v104-*.md 1).
Per game: +4 hp steps on enemy buildings that stand in our half (nearer our core centre), the number of such buildings, the
largest r^2 from our core of a healed one, and our result.
  python3 -I heal104.py OUT.jsonl [--par N]     then  python3 -I heal104.py --sum OUT.jsonl"""
import collections
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

R = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
SEALED = {"inari", "oresund", "varanger"}


def one(row):
    path = "%s/%s_game_%s.replay26" % (R, row["match_id"], row["game"])
    rp = D.read_replay(path)
    us = row["seat"]
    th = "B" if us == "A" else "A"
    cen = {}
    for c in rp.get("map", {}).get("cores", []):
        x, y = D._pos(c.get("position"))
        cen[D.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)
    ents = {}
    steps = 0
    healed = set()
    far = 0
    first = None
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                if k is None:
                    continue
                x, y = D._pos(e.get("position"))
                ents[e["id"]] = (D.team_name(e.get("team", 0)), k, x, y)
            elif "update_hp" in u:
                h = u["update_hp"]
                e = ents.get(h.get("id"))
                if e and h.get("delta", 0) == 4 and e[0] == th and e[1] != "builder_bot":
                    x, y = e[2], e[3]
                    du = (x + .5 - cen[us][0]) ** 2 + (y + .5 - cen[us][1]) ** 2
                    dt = (x + .5 - cen[th][0]) ** 2 + (y + .5 - cen[th][1]) ** 2
                    if du < dt:
                        steps += 1
                        healed.add(h["id"])
                        far = max(far, du)
                        first = r if first is None else first
            elif "remove_entity" in u:
                ents.pop(u["remove_entity"].get("id", 0), None)
    return {"gid": row["gid"], "map": row["map"], "seat": us, "opp": row["opp"], "ver": row["version"],
            "us_w": row["result"] == 1.0, "steps": steps, "n": len(healed), "far2": round(far, 1), "first": first}


def main():
    if sys.argv[1] == "--sum":
        rows = [json.loads(x) for x in open(sys.argv[2])]
        c = collections.defaultdict(collections.Counter)
        for d in rows:
            k = (d["map"], d["seat"])
            c[k]["games"] += 1
            c[k]["losses"] += not d["us_w"]
            if d["steps"]:
                c[k]["heal_games"] += 1
                c[k]["heal_losses"] += not d["us_w"]
                c[k]["steps"] += d["steps"]
                c[k]["far2_gt50"] += d["far2"] > 50
                c[k]["opp_" + d["opp"]] += 1
        print("map seat | games losses | games with enemy heals in our half (of them losses) | heal steps | games where a "
              "healed building was beyond r^2 50 | by opponent")
        for k in sorted(c):
            v = c[k]
            print("%-10s %s | %3d %3d | %3d (%3d) | %5d | %3d | %s" % (k[0], k[1], v["games"], v["losses"], v["heal_games"],
                  v["heal_losses"], v["steps"], v["far2_gt50"],
                  " ".join("%s %d" % (o[4:], n) for o, n in v.most_common() if o.startswith("opp_"))))
        return
    out = sys.argv[1]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 2
    top = {"Clankers", "Pantheon", "TF", "Merch", "Fable", "O(1)", "Coreflood", "Cookie"}
    rows = []
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        d = json.loads(line)
        if d.get("version", 0) >= 66 and d["map"] not in SEALED and \
                os.path.exists("%s/%s_game_%s.replay26" % (R, d["match_id"], d["game"])):
            if any(t.lower() in str(d.get("opp", "")).lower() for t in top):
                rows.append(d)
    print("games", len(rows), flush=True)
    with ProcessPoolExecutor(par) as ex, open(out, "w") as f:
        for d in ex.map(one, rows, chunksize=4):
            f.write(json.dumps(d) + "\n")


if __name__ == "__main__":
    main()
