"""Silent puppet spikes: in the window (R, R+25] of each spike-cell branch, count the turns of an opponent spike that
had one of our entities on its 8 neighbouring tiles at the start of its turn, and whether it fired that turn.

A real opponent spike would shoot whenever an enemy stands beside it (a spike shot hits every enemy on the 8 tiles,
tools/replay/branch.py:23-25 and bots/_judge/chainguard.py:18); the puppet spike shoots only in rounds where the server
record has a shot (branch.py PUPPET act "spike", lines 279-287, called only for recorded actions, lines 252-256).
Baseline (= server game) gives the real opponent's rate; a higher silent rate in an alternative is puppet bias.
Also counts opponent spikes built in the window and the opponent spike turns.
  python3 -I silent.py > silent.out.txt   (writes silent.jsonl)"""
import json
import os
import sys

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import situations  # noqa: E402

WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/judge"
HERE = os.path.dirname(os.path.abspath(__file__))
ALTS = ("none", "local_guard", "home_clear", "narrow", "audit_noidle", "lean")
H = 25
KINDS = ("builder_bot", "conveyor", "splitter", "harvester", "barrier", "core", "gunner", "sentinel", "launcher",
         "spike", "mine")


def kind_of(e):
    for k in KINDS:
        if k in e:
            return k
    return None


def xy(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


def tiles(e):
    x, y = e["x"], e["y"]
    if e["kind"] == "core":
        return [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
    return [(x, y)]


def scan(path, us, R):
    rp = decode.read_replay(path)
    ents = {}
    for c in rp.get("map", {}).get("cores", []):
        x, y = xy(c.get("position"))
        ents[c.get("id", 0)] = {"team": "B" if c.get("team", 0) == 1 else "A", "kind": "core", "x": x, "y": y}
    lo, hi = R + 1, R + H
    st = {"spike_turns": 0, "adj_turns": 0, "adj_fired": 0, "adj_silent": 0, "fired_not_adj": 0, "spikes_built": 0,
          "adj_silent_ourkinds": {}}
    for r, turn in enumerate(rp.get("turns", [])):
        ups = turn.get("updates", [])
        segs = []
        s0 = 0
        for j, u in enumerate(ups):
            if "bot_output" in u:
                segs.append((s0, j, u["bot_output"].get("id", 0)))
                s0 = j + 1
        seg_at = {a: (b, o) for a, b, o in segs}
        j = 0
        while j < len(ups):
            if j in seg_at and lo <= r <= hi:
                b, o = seg_at[j]
                me = ents.get(o)
                if me and me["team"] != us and me["kind"] == "spike":
                    st["spike_turns"] += 1
                    occ = {}
                    for e in ents.values():
                        if e["team"] == us:
                            for t in tiles(e):
                                occ[t] = e["kind"]
                    adj = [occ[(me["x"] + dx, me["y"] + dy)] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                           if (dx or dy) and (me["x"] + dx, me["y"] + dy) in occ]
                    fired = any("fire_turret" in ups[q] and xy(ups[q]["fire_turret"].get("from")) == (me["x"], me["y"])
                                for q in range(j, b))
                    if adj:
                        st["adj_turns"] += 1
                        if fired:
                            st["adj_fired"] += 1
                        else:
                            st["adj_silent"] += 1
                            for k in set(adj):
                                st["adj_silent_ourkinds"][k] = st["adj_silent_ourkinds"].get(k, 0) + 1
                    elif fired:
                        st["fired_not_adj"] += 1
            u = ups[j]
            k = next(iter(u))
            v = u[k]
            if k == "place_entity":
                e = v.get("entity", {})
                x, y = xy(e.get("position"))
                i = e.get("id", 0)
                kd = kind_of(e)
                tm = "B" if e.get("team", 0) == 1 else "A"
                if kd == "spike" and tm != us and i not in ents and lo <= r <= hi:
                    st["spikes_built"] += 1
                ents[i] = {"team": tm, "kind": kd, "x": x, "y": y}
            elif k == "move_builder_bot":
                e = ents.get(v.get("id", 0))
                if e:
                    e["x"], e["y"] = xy(v.get("to"))
            elif k == "remove_entity":
                ents.pop(v.get("id", 0), None)
            j += 1
    return st


def main():
    games = json.load(open(os.path.join(HERE, "games.json")))
    pb = {}
    for l in open(os.path.join(HERE, "per_branch.jsonl")):
        x = json.loads(l)
        pb[(x["gid"], x["alt"])] = x
    out = []
    for gi in games:
        for alt in ALTS:
            s = scan(os.path.join(WORK, gi["gid"], "R%d" % gi["R"], alt + ".replay26"), gi["us"], gi["R"])
            s.update({"gid": gi["gid"], "R": gi["R"], "alt": alt, "losses": pb[(gi["gid"], alt)]["losses"]})
            out.append(s)
    with open(os.path.join(HERE, "silent.jsonl"), "w") as fh:
        for s in out:
            fh.write(json.dumps(s, sort_keys=True) + "\n")
    for alt in ALTS:
        rs = [s for s in out if s["alt"] == alt]
        f = lambda k: sum(s[k] for s in rs)  # noqa: E731
        ok = {}
        for s in rs:
            for k, v in s["adj_silent_ourkinds"].items():
                ok[k] = ok.get(k, 0) + v
        print("%-12s opp spike turns %d | with our entity adjacent %d: fired %d, SILENT %d (%.1f%%) | fired with "
              "nothing adjacent %d | opp spikes built in window %d | silent turns by adjacent kind %s" % (
                  alt, f("spike_turns"), f("adj_turns"), f("adj_fired"), f("adj_silent"),
                  100.0 * f("adj_silent") / max(1, f("adj_turns")), f("fired_not_adj"), f("spikes_built"),
                  dict(sorted(ok.items()))))
    base = {s["gid"]: s for s in out if s["alt"] == "none"}
    for alt in ("local_guard", "home_clear"):
        rs = [s for s in out if s["alt"] == alt]
        gains = [base[s["gid"]]["losses"] - s["losses"] for s in rs]
        xs = [s["adj_silent"] - base[s["gid"]]["adj_silent"] for s in rs]
        zero = [g for g, x in zip(gains, xs) if x <= 0]
        pos = [g for g, x in zip(gains, xs) if x > 0]
        print("\n%s: extra silent adjacent spike turns per game (alt - base) %s" % (alt, xs))
        print("  games with no extra silent turns: %d, their gains %s (mean %s, sign-flip p %s)" % (
            len(zero), zero, "%.2f" % (sum(zero) / len(zero)) if zero else "-",
            "%.4f" % situations.signflip_p(zero) if len(zero) >= 2 else "-"))
        print("  games with extra silent turns: %d, mean gain %s; total gain %d of %d" % (
            len(pos), "%.2f" % (sum(pos) / len(pos)) if pos else "-", sum(pos), sum(gains)))
        print("  total extra silent adjacent spike turns %d vs total loss gain %d" % (sum(xs), sum(gains)))


if __name__ == "__main__":
    main()
