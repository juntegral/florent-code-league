"""Who damages us and who kills our entities in the spike-cell branches (window (R, R+25]), by attacker kind, and the
per-game link between our loss reduction and puppet breakage. Read-only over the judge's branch replays.

Attribution: in a .replay26 turn the updates a unit causes come before the bot_output row carrying its id
(tools/replay/branch.py docstring, lines 14-16), so a damage row is credited to the unit whose bot_output closes its
segment; rows after the last bot_output are the engine phase ("engine").
  python3 -I attrib.py > attrib.out.txt   (writes per_game.jsonl)"""
import json
import os
import sys

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import judge  # noqa: E402
import situations  # noqa: E402

WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/judge"
HERE = os.path.dirname(os.path.abspath(__file__))
ALTS = ("none", "local_guard", "home_clear")
H = 25
KINDS = ("builder_bot", "conveyor", "splitter", "harvester", "barrier", "core", "gunner", "sentinel", "launcher",
         "spike", "mine")


def kind_of(e):
    for k in KINDS:
        if k in e:
            return k
    return None


def attrib(path, us, R):
    rp = decode.read_replay(path)
    ents = {}
    for c in rp.get("map", {}).get("cores", []):
        ents[c.get("id", 0)] = ("B" if c.get("team", 0) == 1 else "A", "core")
    lo, hi = R + 1, R + H
    dmg_by = {}       # attacker label -> damage events on our entities
    kill_by = {}      # attacker label of the last damage -> our losses
    last = {}         # our entity id -> attacker label of its last damage
    damaged = {}
    for r, turn in enumerate(rp.get("turns", [])):
        seg = []
        ups = turn.get("updates", [])
        # attacker of each row: owner of the bot_output closing its segment
        owner = [None] * len(ups)
        cur = []
        for j, u in enumerate(ups):
            if "bot_output" in u:
                i = u["bot_output"].get("id", 0)
                for q in cur:
                    owner[q] = i
                cur = []
            else:
                cur.append(j)
        snap = dict(ents)
        for j, u in enumerate(ups):
            k = next(iter(u))
            v = u[k]
            if k == "place_entity":
                e = v.get("entity", {})
                ents[e.get("id", 0)] = ("B" if e.get("team", 0) == 1 else "A", kind_of(e))
            elif k == "update_hp" and v.get("delta", 0) < 0:
                i = v.get("id", 0)
                t = ents.get(i)
                damaged.setdefault(i, set()).add(r)
                if t and t[0] == us and lo <= r <= hi:
                    o = owner[j]
                    ot = ents.get(o) or snap.get(o)
                    lab = "engine" if o is None else ("%s:%s" % ("opp" if ot and ot[0] != us else "us",
                                                                 ot[1] if ot else "?"))
                    dmg_by[lab] = dmg_by.get(lab, 0) + 1
                    last[i] = lab
            elif k == "remove_entity":
                i = v.get("id", 0)
                t = ents.pop(i, None)
                if t and t[0] == us and t[1] != "core" and lo <= r <= hi and (
                        r in damaged.get(i, ()) or r - 1 in damaged.get(i, ())):
                    lab = last.get(i, "?")
                    kill_by[lab] = kill_by.get(lab, 0) + 1
    return dmg_by, kill_by


def main():
    games = json.load(open(os.path.join(HERE, "games.json")))
    pb = {}
    for l in open(os.path.join(HERE, "per_branch.jsonl")):
        x = json.loads(l)
        pb[(x["gid"], x["alt"])] = x
    tot = {a: ({}, {}) for a in ALTS}
    per = []
    for gi in games:
        g, R, us = gi["gid"], gi["R"], gi["us"]
        rec = {"gid": g, "R": R}
        for alt in ALTS:
            d, k = attrib(os.path.join(WORK, g, "R%d" % R, alt + ".replay26"), us, R)
            for src, dst in ((d, tot[alt][0]), (k, tot[alt][1])):
                for a, n in src.items():
                    dst[a] = dst.get(a, 0) + n
            rec[alt] = {"dmg_by": d, "kill_by": k, "losses": pb[(g, alt)]["losses"],
                        "broken": pb[(g, alt)]["failed"] + pb[(g, alt)]["dropped"]}
        per.append(rec)
    with open(os.path.join(HERE, "per_game.jsonl"), "w") as fh:
        for r in per:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    for alt in ALTS:
        print("%-12s damage events on us by attacker %s" % (alt, dict(sorted(tot[alt][0].items()))))
        print("%-12s our losses by attacker of last hit %s" % (alt, dict(sorted(tot[alt][1].items()))))
    for alt in ("local_guard", "home_clear"):
        print("\n== %s vs none, per game (gain = base losses - alt losses; extra_broken = alt broken - base broken; "
              "broken = PUPPET_FAIL + dropped script actions in window)" % alt)
        gains, extra = [], []
        for r in per:
            gain = r["none"]["losses"] - r[alt]["losses"]
            xb = r[alt]["broken"] - r["none"]["broken"]
            gb = r["none"]["kill_by"].get("opp:builder_bot", 0) - r[alt]["kill_by"].get("opp:builder_bot", 0)
            gs = r["none"]["kill_by"].get("opp:spike", 0) - r[alt]["kill_by"].get("opp:spike", 0)
            gains.append(gain)
            extra.append(xb)
            print("  %s R%-3d gain %+3d  extra_broken %+4d  gain from opp-builder kills %+3d, from opp-spike kills %+3d"
                  % (r["gid"][:13], r["R"], gain, xb, gb, gs))
        n = len(gains)
        mg, mx = sum(gains) / n, sum(extra) / n
        cov = sum((a - mg) * (b - mx) for a, b in zip(gains, extra))
        va = sum((a - mg) ** 2 for a in gains)
        vb = sum((b - mx) ** 2 for b in extra)
        rho = cov / (va * vb) ** 0.5 if va and vb else float("nan")
        # Spearman
        def rank(xs):
            o = sorted(range(len(xs)), key=lambda i: xs[i])
            rk = [0.0] * len(xs)
            i = 0
            while i < len(o):
                j = i
                while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
                    j += 1
                for q in range(i, j + 1):
                    rk[o[q]] = (i + j) / 2.0 + 1
                i = j + 1
            return rk
        ra, rb = rank(gains), rank(extra)
        ma, mb = sum(ra) / n, sum(rb) / n
        sp = sum((a - ma) * (b - mb) for a, b in zip(ra, rb)) / (
            sum((a - ma) ** 2 for a in ra) * sum((b - mb) ** 2 for b in rb)) ** 0.5
        lo_ = [g for g, x in zip(gains, extra) if x <= 0]
        hi_ = [g for g, x in zip(gains, extra) if x > 0]
        print("  Pearson r(gain, extra_broken) %.3f, Spearman %.3f" % (rho, sp))
        print("  games with extra_broken <= 0: %d, mean gain %s, gains %s" % (
            len(lo_), "%.2f" % (sum(lo_) / len(lo_)) if lo_ else "-", lo_))
        print("  games with extra_broken > 0: %d, mean gain %s" % (len(hi_), "%.2f" % (sum(hi_) / len(hi_)) if hi_ else "-"))
        if len(lo_) >= 2:
            print("  sign-flip p of gain in extra_broken<=0 games: %.4f" % situations.signflip_p(lo_))
        tb = sum(r["none"]["kill_by"].get("opp:builder_bot", 0) - r[alt]["kill_by"].get("opp:builder_bot", 0) for r in per)
        ts = sum(r["none"]["kill_by"].get("opp:spike", 0) - r[alt]["kill_by"].get("opp:spike", 0) for r in per)
        print("  total gain %d: from opp builder kills %d, from opp spike kills %d, other %d" % (
            sum(gains), tb, ts, sum(gains) - tb - ts))


if __name__ == "__main__":
    main()
