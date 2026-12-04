"""Part A: server replays where an enemy sentinel / gunner shoots our core, and whether bots/v16 defense.py mob()
("DEF.mob") would have fired there. The replay has no decision marks, so mob()'s conditions are re-run on the replay
state round by round (engine constants from fcode GameConstants):
  shooters  enemy sentinel/gunner that hit our core foot in the last 5 rounds (mob: r - seen <= 5, hits_core)
  dmg_in    9 a round per sentinel (18 / 2), 7 per gunner (7 / 1)
  heal_in   4 x our builders that healed the core in the last 2 rounds (mob: J_HEAL claims of 2 rounds)
  core_left core HP / (dmg_in - heal_in); no_hold = dmg_in > heal_in + 4
  per builder within Chebyshev 20 of the core (s_healcore gate) and per shooter (3 nearest):
    steps   Manhattan distance to the nearest free orthogonal stand of the shooter (lower bound: walls and pieces on
            the way are not walked around; spike reach is not excluded)
    att     min(free stands, 1 + our builders with man(b, t) - 1 < core_left); net = 2 att - (4 if the enemy healed it)
    kill_at steps + ceil(hp / net); fires when kill_at < core_left or (no_hold and steps < core_left)
    handed to act_turret instead (not a mob fire) when a spike is payable now (scale from our alive pieces) and
            steps + 1 + ceil(hp / 12) * 4 <= kill_at, or a counter-sentinel likewise (ceil(hp / 18) * 2)
    a hit needs Ti >= 2 and steps == 0; walking toward it is also a DEF.mob fire ("walk").
Not modelled: siege membership (s_healcore skips siege members), earlier steps of the chain (s_safety), claims.
  python3 -I mob_scenes.py REPLAY..."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

SDMG, SCD, GDMG, GCD, HEAL, BAD = 18, 2, 7, 1, 4, 2
SPK_D, SPK_CD = 12, 4
SCALE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20}


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def pos_at(lf, r):
    q = (lf["x"], lf["y"])
    for pp in lf.get("path", ()):
        if pp[0] <= r:
            q = (pp[1], pp[2])
        else:
            break
    return q


def alive(lf, r):
    return lf["born"] <= r and (lf["died"] is None or lf["died"] > r)


def scene(path):
    base = os.path.basename(path)[:-4]
    us = base[-1]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, life, R, H = d["events"], d["lifetimes"], d["rounds"], d["header"]
    W, Hh = H["width"], H["height"]
    wall = {(x, y) for y, row in enumerate(H["rows"]) for x, c in enumerate(row) if c in "15"}  # 1 wall, 5 pit (schema.md TileRow)
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    foot = {(cores[us][0] + a, cores[us][1] + b) for a in (0, 1) for b in (0, 1)}
    cd = lambda p: min(ch(p, f) for f in foot)  # noqa: E731
    lost = d["result"]["winner"] == th
    shots = {}
    for e in ev:
        if e[1] == "fire" and e[2] == th and e[3] in ("sentinel", "gunner") and (e[6], e[7]) in foot:
            shots.setdefault((e[4], e[5]), []).append(e[0])
    out = []
    if not shots:
        return base, lost, d["result"]["win_condition"], out
    heals = {}
    for e in ev:
        if e[1] == "heal" and e[3] == us and (e[6], e[7]) in foot:
            heals.setdefault(e[0], set()).add(e[2])
    ehealed = {}
    for e in ev:
        if e[1] == "heal" and e[3] == th:
            ehealed.setdefault((e[6], e[7]), []).append(e[0])
    hpev = {}
    for e in ev:
        if e[1] == "damage":
            hpev.setdefault(e[2], []).append((e[0], e[8]))
    turrets = [lf for lf in life if lf["team"] == th and lf["kind"] in ("sentinel", "gunner")]
    ours_b = [lf for lf in life if lf["team"] == us and lf["kind"] == "builder_bot"]
    pieces = [lf for lf in life if lf["kind"] not in ("builder_bot", "core", "mine")]
    last = d["result"]["turns"]
    for p, rs in sorted(shots.items(), key=lambda kv: kv[1][0]):
        lf = next((l for l in turrets if (l["x"], l["y"]) == p and l["born"] <= rs[0] and
                   (l["died"] is None or l["died"] >= rs[0])), None)
        if lf is None:
            continue
        r0, r1 = rs[0], min(rs[-1] + 5, last - 1, (lf["died"] or 10 ** 9) - 1)
        first_fire = None
        reasons = {}
        best = None
        for r in range(r0, r1 + 1):
            if r >= len(R):
                break
            # all shooters on our core this round (seen within 5 rounds)
            sh = []
            for q, qs in shots.items():
                if any(r - 5 <= x <= r for x in qs):
                    ql = next((l for l in turrets if (l["x"], l["y"]) == q and alive(l, r)), None)
                    if ql:
                        sh.append((q, ql))
            if not any(q == p for q, _ in sh):
                continue
            dmg_in = sum(SDMG / SCD if ql["kind"] == "sentinel" else GDMG / GCD for _, ql in sh)
            hl = set()
            for x in (r - 2, r - 1, r):
                hl |= heals.get(x, set())
            heal_in = HEAL * len(hl)
            chp = R[r][us]["core_hp"]
            core_left = chp / (dmg_in - heal_in) if dmg_in > heal_in else 10 ** 6
            no_hold = dmg_in > heal_in + HEAL
            ti = R[r][us]["titanium"]
            scale = 1 + sum(SCALE.get(l["kind"], 0) for l in life if l["team"] == us and alive(l, r)) / 100.0
            spike_cost, sent_cost = int(20 * scale), int(30 * scale)
            occ = {pos_at(l, r) for l in pieces if alive(l, r)}
            goals = {(p[0] + a, p[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            goals = {g for g in goals if 0 <= g[0] < W and 0 <= g[1] < Hh and g not in wall and g not in occ}
            thp = lf["max_hp"]
            for (rr, h) in hpev.get(lf["id"], ()):
                if rr <= r:
                    thp = h
            healed = any(r - 10 <= x <= r for x in ehealed.get(p, ()))
            bots = [(b["id"], pos_at(b, r)) for b in ours_b if alive(b, r)]
            nspk = sum(1 for l in life if l["team"] == us and l["kind"] == "spike" and alive(l, r) and
                       ch(pos_at(l, r), p) <= 1)
            for bid, here in bots:
                if cd(here) > 20:
                    reasons["far"] = reasons.get("far", 0) + 1
                    continue
                # mob takes the 3 nearest shooters; skip when p is not among them for this builder
                near3 = [q for q, _ in sorted(sh, key=lambda s: man(here, s[0]))[:3]]
                if p not in near3:
                    continue
                if not goals and man(here, p) > 1:
                    reasons["no stand"] = reasons.get("no stand", 0) + 1
                    continue
                steps = 0 if (here in goals or man(here, p) == 1) else min(man(here, g) for g in goals)
                n_ours = 1 + sum(1 for _, b in bots if man(b, p) - 1 < core_left)
                att = min(max(1, len(goals | ({here} if steps == 0 else set()))), n_ours)
                net = BAD * att - (HEAL if healed else 0)
                if net <= 0:
                    reasons["healed"] = reasons.get("healed", 0) + 1
                    continue
                kill_at = steps + -(-thp // net)
                if not (kill_at < core_left or (no_hold and steps < core_left)):
                    reasons["ledger"] = reasons.get("ledger", 0) + 1
                    continue
                if nspk < 2 and ti >= spike_cost and steps + 1 + -(-thp // SPK_D) * SPK_CD <= kill_at:
                    reasons["spike path"] = reasons.get("spike path", 0) + 1
                    continue
                if lf["kind"] == "sentinel" and ti >= sent_cost and steps + 1 + -(-thp // SDMG) * SCD <= kill_at:
                    reasons["sentinel path"] = reasons.get("sentinel path", 0) + 1
                    continue
                act = "hit" if steps == 0 and ti >= BAD else ("wait" if steps == 0 else "walk")
                if first_fire is None:
                    first_fire = (r, act, here, steps, kill_at, round(min(core_left, 9999), 1), ti, chp, att, thp)
                break
            if best is None:
                near = sorted(man(b, p) for _, b in bots if cd(b) <= 20)
                best = (chp, ti, near[:4])
        dead = lf["died"]
        out.append(dict(kind=lf["kind"], tile=p, r0=r0, r1=rs[-1], died=dead, nshots=len(rs), first=best,
                        fire=first_fire, reasons=reasons,
                        our_hits=sum(1 for e in ev if e[1] == "attack" and e[3] == us and (e[6], e[7]) == p and
                                     lf["born"] <= e[0] <= (dead or 10 ** 9))))
    return base, lost, d["result"]["win_condition"], out


if __name__ == "__main__":
    n_sc = n_fire = 0
    games = {}
    for path in sys.argv[1:]:
        base, lost, wc, out = scene(path)
        if not out:
            continue
        fold = os.path.basename(os.path.dirname(path))
        games[(fold, base)] = (lost, any(o["fire"] for o in out))
        print("== %s/%s %s %s" % (fold, base, "LOSS" if lost else "win", wc))
        for o in out:
            n_sc += 1
            chp, ti, near = o["first"] or (None, None, [])
            f = o["fire"]
            if f:
                n_fire += 1
                v = "WOULD FIRE r%d %s builder %s steps %d kill_at %d core_left %s Ti %d core %d att %d thp %d" % f
            else:
                v = "would not: " + ", ".join("%s x%d" % kv for kv in sorted(o["reasons"].items(), key=lambda kv: -kv[1]))
            print("  %s %s r%d-%d died %s shots %d | core %s Ti %s builders (man) %s | our hits %d | %s" % (
                o["kind"], o["tile"], o["r0"], o["r1"], o["died"], o["nshots"], chp, ti, near, o["our_hits"], v))
    nl = sum(1 for v in games.values() if v[0])
    nlf = sum(1 for v in games.values() if v[0] and v[1])
    print("SUM scenes %d, would fire %d; games with core shots %d, losses %d, losses where mob would fire %d" % (
        n_sc, n_fire, len(games), nl, nlf))
