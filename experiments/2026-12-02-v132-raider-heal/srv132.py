#!/usr/bin/env python3
"""v132 server read (docs/build-v132-raider-heal-2026-12-02.md 1): what kills our raider spikes on the enemy side?

  python3 -I srv132.py REPLAYDIR OUT.jsonl [--min-ver 80]
Games: ops/scoreboard_rows.jsonl rows on sognefjord (both seats) and hallands seat B (the seats with live raiders), held-out
games skipped (tools/replay/holdout.py); never reads ops/cache/match_info*. game() also reads local replays.
Per our spike on the enemy half (Chebyshev to the enemy core block < to mine): born, died, hits by enemy spike fire, by
enemy builder attack, by turrets (fire events on its tile), enemy spikes within r2 2 of it while it stood (built before it
= "pre", after it = "counter": how many and rounds after ours), the most enemy spikes reaching it at once, our heals on it,
enemy heals on those enemy spikes."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402


def cheb_block(x, y, c):
    dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
    dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
    return max(dx, dy)


def d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def game(path, seat, d=None):
    d = d or D.decode(path, with_entities=True)
    T = d["result"]["turns"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    en = "B" if seat == "A" else "A"
    M, E = cores[seat], cores[en]
    life = d["lifetimes"]
    ours = [l for l in life if l["team"] == seat and l["kind"] == "spike" and
            cheb_block(l["x"], l["y"], E) < cheb_block(l["x"], l["y"], M)]
    esp = [l for l in life if l["team"] == en and l["kind"] == "spike"]
    ev = d["events"]
    fires, atk, heals = {}, {}, []
    for e in ev:
        if e[1] == "fire" and e[2] == en:
            fires.setdefault((e[6], e[7]), []).append((e[0], e[3]))
        elif e[1] == "attack" and e[3] == en:
            atk.setdefault((e[6], e[7]), []).append(e[0])
        elif e[1] == "heal":
            heals.append(e)
    out = []
    for s in ours:
        t = (s["x"], s["y"])
        end = s["died"] if s["died"] is not None else T
        hs = sum(1 for r, k in fires.get(t, []) if s["born"] <= r <= end and k == "spike")
        ht = sum(1 for r, k in fires.get(t, []) if s["born"] <= r <= end and k != "spike")
        hb = sum(1 for r in atk.get(t, []) if s["born"] <= r <= end)
        cs = [x for x in esp if d2((x["x"], x["y"]), t) <= 2 and x["born"] < end and
              (x["died"] is None or x["died"] > s["born"])]
        new = [x for x in cs if x["born"] >= s["born"]]
        mx = 0
        for r in range(s["born"], end, 2):
            mx = max(mx, sum(1 for x in cs if x["born"] <= r and (x["died"] is None or x["died"] > r)))
        csid = {(x["x"], x["y"]) for x in cs}
        oh = sum(1 for e in heals if e[3] == seat and (e[6], e[7]) == t and s["born"] <= e[0] <= end)
        eh = sum(1 for e in heals if e[3] == en and (e[6], e[7]) in csid and s["born"] <= e[0] <= end)
        out.append({"t": t, "born": s["born"], "died": s["died"], "turns": T, "life": end - s["born"],
                    "hits_spike": hs, "hits_builder": hb, "hits_turret": ht, "counter": len(new),
                    "counter_dr": min((x["born"] - s["born"] for x in new), default=None), "pre": len(cs) - len(new),
                    "max_hit": mx, "our_heals": oh, "en_heals": eh, "cE": cheb_block(t[0], t[1], E)})
    rd = d["rounds"]
    ti = {R: rd[R][en]["titanium_collected"] for R in (300, 500) if len(rd) > R}
    alive = {R: sum(1 for s in ours if s["born"] <= R and (s["died"] is None or s["died"] > R)) for R in (300, 500)
             if T > R}
    return out, ti, alive, d["result"]


def main():
    REP, OUT = sys.argv[1], sys.argv[2]
    MINV = int(sys.argv[sys.argv.index("--min-ver") + 1]) if "--min-ver" in sys.argv else 80
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    have = {n[:-9] for n in os.listdir(REP) if n.endswith(".replay26")}
    ho = Holdout()
    n = 0
    with open(OUT, "w") as f:
        for r in rows:
            if (r.get("version") or 0) < MINV or r["gid"] not in have:
                continue
            if not (r.get("map") == "sognefjord" or (r.get("map") == "hallands" and r["seat"] == "B")):
                continue
            if ho.why(r.get("match_id"), r.get("map"), r.get("opp_id")):
                continue
            n += 1
            try:
                sp, ti, alive, res = game(os.path.join(REP, r["gid"] + ".replay26"), r["seat"])
            except Exception as ex:  # noqa: BLE001
                f.write(json.dumps({"gid": r["gid"], "err": str(ex)[:100]}) + "\n")
                continue
            f.write(json.dumps({"gid": r["gid"], "map": r["map"], "seat": r["seat"], "opp": r.get("opp"),
                                "ver": r.get("version"), "result": r.get("result"), "turns": res["turns"],
                                "en_ti": ti, "alive": alive, "spikes": sp}) + "\n")
    print("games", n)


if __name__ == "__main__":
    main()
