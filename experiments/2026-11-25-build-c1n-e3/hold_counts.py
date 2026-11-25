"""C1n on-run counts (firing and scene check only, not an effect): for the local reruns of the 14 hold fire games of
argument 8 (experiments/2026-11-25-build-c1b1/rungames.py: record puppet of the opponent, server seat and mapSeed,
--tle 10), per arm tag:
  takes, and at the take (a) line to core / (b) a clear line (the bot's own V3LOG take line `line= clear=`),
  releases by reason (V3LOG `ld release (x,y) hold ...`), holds still on at the game's end,
  Ti spent on hold heals (`ld hold heal` events, 1 Ti each, R-HEAL-01),
  H fate (from the local replay, full information: the harvester on the held tile alive at the release / at the end),
  W4: during each hold, my gunners or spikes placed by other units that reach the spike beside H (gunner line 3
  straight / 2 diagonal, spike Chebyshev 1: defend.covered_by, R-SPK-01), and whether that spike died during the hold.
  python3 -I experiments/2026-11-25-build-c1n-e3/hold_counts.py TAG [TAG ...]"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa
import decode  # noqa

LN = re.compile(r"V3LOG r=(\d+) id=(\d+) num=(\S+) pos=\((\d+),(\d+)\) (.*)")
TAKE = re.compile(r"ld hold take \((\d+),(\d+)\) m=(\d+) hp=(\d+) line=(\d)(?: clear=(\d))?")
REL = re.compile(r"ld release \((\d+),(\d+)\) (hold [a-z ]+)")
HEAL = re.compile(r"ld hold heal \((\d+),(\d+)\)")


def covers(kind, g, t):
    dx, dy = t[0] - g[0], t[1] - g[1]
    if kind == "spike":
        return max(abs(dx), abs(dy)) == 1
    return (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and max(abs(dx), abs(dy)) <= (3 if dx == 0 or dy == 0 else 2)


def arm(tag):
    gs, _ = common.load()
    tot = collections.Counter()
    rows = []
    for g in sorted(gs, key=lambda g: g["gid"]):
        W = os.path.join(common.WORK, g["gid"])
        if g["arm"] != "hold" or g["holdout"] or not os.path.isfile(os.path.join(W, tag + ".err")):
            continue
        tot["games"] += 1
        open_ = {}   # unit id -> take row
        for ln in open(os.path.join(W, tag + ".err"), errors="replace"):
            m = LN.match(ln.rstrip("\n"))
            if not m:
                continue
            r, uid = int(m.group(1)), int(m.group(2))
            for part in m.group(6).split("; "):
                t = TAKE.search(part)
                if t:
                    e = {"gid": g["gid"], "team": g["team"][:10], "map": g["map"], "seat": g["seat"], "r": r, "unit": uid,
                         "H": [int(t.group(1)), int(t.group(2))], "m": int(t.group(3)), "hp": int(t.group(4)),
                         "a": int(t.group(5)), "b": None if t.group(6) is None else int(t.group(6)), "heals": 0,
                         "end_r": None, "why": None}
                    open_[uid] = e
                    rows.append(e)
                    continue
                h = HEAL.search(part)
                if h and uid in open_:
                    open_[uid]["heals"] += 1
                    continue
                rl = REL.search(part)
                if rl and uid in open_:
                    open_[uid]["end_r"] = r
                    open_[uid]["why"] = rl.group(3)
                    del open_[uid]
        loc = os.path.join(W, tag + ".replay26")
        d = decode.decode(loc, with_entities=True)
        life = d["lifetimes"]
        last = d.get("turns") or d.get("result", {}).get("turns")
        for e in [e for e in rows if e["gid"] == g["gid"]]:
            r0 = e["r"]
            r1 = e["end_r"] if e["end_r"] is not None else 10 ** 6
            hx, hy = e["H"]
            hs = [L for L in life if L["kind"] == "harvester" and L["team"] == g["seat"] and L["x"] == hx and L["y"] == hy
                  and L["born"] <= r0 and (L["died"] is None or L["died"] >= r0)]
            hd = hs[0]["died"] if hs else None
            e["H_died"] = hd
            e["H_alive_at_end_of_hold"] = hd is None or hd > r1
            sp = [L for L in life if L["kind"] == "spike" and L["team"] != g["seat"] and max(abs(L["x"] - hx), abs(L["y"] - hy)) == 1
                  and L["born"] <= r0 and (L["died"] is None or L["died"] >= r0)]
            e["spikes"] = [[L["x"], L["y"], L["died"]] for L in sp]
            e["spike_died_in_hold"] = any(L["died"] is not None and L["died"] <= r1 for L in sp)
            ans = [L for L in life if L["team"] == g["seat"] and L["kind"] in ("gunner", "spike") and r0 <= L["born"] <= r1
                   and any(covers(L["kind"], (L["x"], L["y"]), (s["x"], s["y"])) for s in sp)]
            e["answers_built_in_hold"] = [[L["kind"], L["x"], L["y"], L["born"]] for L in ans]
    for e in rows:
        tot["takes"] += 1
        tot["take_a%s_b%s" % (e["a"], e["b"])] += 1
        tot["release " + (e["why"] or "none (on at game end)")] += 1
        tot["heal_ti"] += e["heals"]
        tot["H_alive_at_end_of_hold"] += e["H_alive_at_end_of_hold"]
        tot["spike_died_in_hold"] += e["spike_died_in_hold"]
        tot["holds_with_answer_built"] += bool(e["answers_built_in_hold"])
    return tot, rows


if __name__ == "__main__":
    print("$ python3 -I experiments/2026-11-25-build-c1n-e3/hold_counts.py " + " ".join(sys.argv[1:]))
    for tag in sys.argv[1:]:
        tot, rows = arm(tag)
        print("== %s" % tag)
        for k in sorted(tot):
            print("  %-40s %d" % (k, tot[k]))
        for e in rows:
            print("  %s %s %s r%d u%d H%s m=%d hp=%d a=%s b=%s heals=%d end=%s %s H_died=%s spikes=%s answers=%s" % (
                e["team"], e["map"], e["seat"], e["r"], e["unit"], e["H"], e["m"], e["hp"], e["a"], e["b"], e["heals"],
                e["end_r"], e["why"], e["H_died"], e["spikes"], e["answers_built_in_hold"]))
