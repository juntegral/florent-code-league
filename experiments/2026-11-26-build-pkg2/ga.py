"""Check 4 of docs/build-pkg2-2026-11-26.md: the (ㄱ) tool of argument 11 13.3 ("base-record replay with M1 on"), run on the 35
v20 holdn games as a smoke test. Facts only, no verdict.
  arm = PKG2_NOM2 (base26 + P5 + M1), base = PKG2_BASE (base26 + P5); both before the same puppet: run2.py pair "g" (the record
  puppet of the server game's opponent from round 0, both switched to the react puppet from FROM = min(r_div) - 1, the
  pkg1b cf.py pattern; FROM None: neither left the server game, the record runs are the pair).
  In the BASE run: our first titanium harvester killed by a spike (truth.py; the losstag rule: removed at r_death with damage in
  that round or the one before and an enemy spike on its 8 neighbours that fired then). The deciding spike = the enemy spike
  that shot it first (the first fire_turret from an enemy spike tile to the harvester tile); its tile S, placement round
  r_place, first shot r_shot.
  r_k is read two ways (13.3 names "the round" of the first kill; 7.2 / 12.1 the death round): R = r_death and R = r_shot.
  For each R, in the ARM run:
    spike_on_S   an enemy spike stands on S at some round in [R, R+9] (first such round)
    h_alive      a harvester of ours stands on the harvester tile at R+9
    blocked      no spike_on_S and h_alive (13.3 막힘, first form)
    mine_kill    an enemy builder died on one of our mines on the harvester's 8 neighbours at a round <= R+9 (13.3: the placer
                 dying on a ring mine first also counts as blocked; the placer's identity is not matched across runs)
    retries      PUPPET_RETRY spike lines of the arm's puppet aimed at S, or at a tile on the harvester's 8 neighbours, rounds
                 <= R+9 (tools/replay/branch.py:556-584)
    other_spike  enemy spikes on other tiles of the harvester's 8 neighbours in [R-9, R+9] in the arm
    base_alive   the base run has a harvester of ours on the tile at R+9 (13.3 구분 안 됨)
  Also: the arm's mine on S at r_place - 1 (was the recorded spot covered), the arm's first `DL pkg2 ring start` for the ore.
  python3 -I experiments/2026-11-26-build-pkg2/ga.py > experiments/2026-11-26-build-pkg2/ga.md"""
import glob, json, os, re, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import truth  # noqa: E402
import decode  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/pkg2/srv"
RXR = re.compile(r"PUPPET_RETRY r(\d+) id(\d+) spike at \((\d+), (\d+)\) for \((\d+), (\d+)\)")
RXS = re.compile(r"^DL pkg2 ring start r(\d+) \S+ u\d+ (\d+),(\d+) ")


def first_kill(T, us):
    """Our first spike-killed titanium harvester in T: (x, y, r_born, r_death, S, r_place, r_shot) or None."""
    them = 1 - us
    hp = {}
    fires = {}
    for e in T.events:
        if e[1] == "hp" and e[3] < 0:
            hp.setdefault(e[2], set()).add(e[0])
        elif e[1] == "fire":
            fires.setdefault(e[0], []).append(e[2:])
    best = None
    for (x, y), recs in T.blds.items():
        if T.env(x, y) != "ore_titanium":
            continue
        for r0, rr, kind, team, i in recs:
            if kind != "harvester" or team != us or rr is None:
                continue
            dmg = hp.get(i, set())
            if rr not in dmg and rr - 1 not in dmg:
                continue
            ok = False
            for q in (rr, rr - 1):
                for fx, fy, tx, ty in fires.get(q, ()):
                    b = T.at(fx, fy, q)
                    if b and b[0] == "spike" and b[1] == them and max(abs(fx - x), abs(fy - y)) == 1:
                        ok = True
            if not ok:
                continue
            if best is not None and best[3] <= rr:
                continue
            # the deciding spike: the first enemy spike shot at this tile during the harvester's life
            S = None
            for q in range(r0, rr + 1):
                for fx, fy, tx, ty in fires.get(q, ()):
                    if (tx, ty) == (x, y):
                        b = T.at(fx, fy, q)
                        if b and b[0] == "spike" and b[1] == them:
                            S = (fx, fy, q, T.byid[b[2]][0])
                            break
                if S:
                    break
            if S is None:
                continue
            best = (x, y, r0, rr, (S[0], S[1]), S[3], S[2])
    return best


def window(T, R, x, y, S, us, ret):
    them = 1 - us
    out = {}
    sp = None
    for q in range(R, R + 10):
        b = T.at(S[0], S[1], q)
        if b and b[0] == "spike" and b[1] == them:
            sp = q
            break
    out["spike_on_S"] = sp
    h = T.at(x, y, R + 9)
    out["h_alive"] = bool(h and h[0] == "harvester" and h[1] == us)
    out["blocked"] = sp is None and out["h_alive"]
    mk = 0
    for e in T.events:
        if e[1] == "mine" and e[0] <= R + 9 and max(abs(e[4] - x), abs(e[5] - y)) == 1:
            m = T.byid.get(e[2])
            if m and m[3] == us and T.bot_team.get(e[3]) == them:
                mk += 1
    out["mine_kill"] = mk
    out["retries"] = [t for t in ret if t[0] <= R + 9 and (t[2] == S or max(abs(t[1][0] - x), abs(t[1][1] - y)) == 1)]
    other = set()
    for q in range(R - 9, R + 10):
        for sx, sy, i in T.spikes_near(x, y, q, them):
            if (sx, sy) != S:
                other.add((sx, sy))
    out["other_spike"] = sorted(other)
    return out


def main():
    print("$ python3 -I experiments/2026-11-26-build-pkg2/ga.py > experiments/2026-11-26-build-pkg2/ga.md\n")
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "runs", "*_game_*.json"))):
        g = json.load(open(f))
        if "pairs" not in g:
            continue
        pp = g["pairs"]["g"]
        work = os.path.join(SCR, g["gid"])
        us = 0 if g["seat"] == "A" else 1
        TB = truth.Truth(os.path.join(work, pp["ref_run"] + ".replay26"))
        k = first_kill(TB, us)
        row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "from": pp["react_from"], "r_part": pp["r_part"], "kill": k}
        if k is not None:
            x, y, r0, rd, S, rpl, rsh = k
            arm = os.path.join(work, pp["arm_run"])
            TA = truth.Truth(arm + ".replay26")
            ov = decode.overlays(arm + ".replay26")
            ret = []
            for r, i, txt in ov["stdout"]:
                for m in RXR.finditer(txt):
                    ret.append((int(m.group(1)), (int(m.group(3)), int(m.group(4))), (int(m.group(5)), int(m.group(6)))))
            b = TA.at(S[0], S[1], rpl - 1)
            row["arm_mine_on_S_before"] = bool(b and b[0] == "mine" and b[1] == us)
            row["arm_h_at_place"] = bool((lambda h: h and h[0] == "harvester" and h[1] == us)(TA.at(x, y, rpl)))
            st = None
            for l in open(arm + ".err").read().splitlines():
                m = RXS.match(l)
                if m and (int(m.group(2)), int(m.group(3))) == (x, y):
                    st = int(m.group(1))
                    break
            row["arm_ring_start"] = st
            for name, R in (("death", rd), ("shot", rsh)):
                w = window(TA, R, x, y, S, us, ret)
                hb = TB.at(x, y, R + 9)
                w["base_alive"] = bool(hb and hb[0] == "harvester" and hb[1] == us)
                row[name] = w
        rows.append(row)
    print("| game | opponent | map | FROM / r_part | base: H tile, born, r_death; S, r_place, r_shot | arm ring start | arm mine on S at r_place-1 | arm H at r_place | R=death: spike on S / H alive / blocked / mine kill / retries / other spikes / base alive | R=shot: same |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    C = Counter()
    for r in rows:
        C["games"] += 1
        k = r["kill"]
        if k is None:
            print("| %s | %s | %s | %s / %s | none | | | | | |" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["from"], r["r_part"]))
            continue
        C["with_kill"] += 1
        C["arm_mine_on_S_before"] += r["arm_mine_on_S_before"]
        cells = []
        for name in ("death", "shot"):
            w = r[name]
            C[name + "_blocked"] += w["blocked"]
            C[name + "_h_alive"] += w["h_alive"]
            C[name + "_spike_on_S"] += w["spike_on_S"] is not None
            C[name + "_mine_kill_games"] += w["mine_kill"] > 0
            C[name + "_retry_games"] += bool(w["retries"])
            C[name + "_base_alive"] += w["base_alive"]
            C[name + "_blocked_or_minekill"] += w["blocked"] or (w["mine_kill"] > 0 and w["h_alive"])
            cells.append("%s / %d / %d / %d / %s / %s / %d" % (w["spike_on_S"], w["h_alive"], w["blocked"], w["mine_kill"],
                                                               [(t[0], t[1]) for t in w["retries"]][:3], w["other_spike"][:3], w["base_alive"]))
        print("| %s | %s | %s | %s / %s | (%d,%d) %d %d; (%d,%d) %d %d | %s | %d | %d | %s | %s |" % (
            r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["from"], r["r_part"], k[0], k[1], k[2], k[3], k[4][0], k[4][1],
            k[5], k[6], r["arm_ring_start"], r["arm_mine_on_S_before"], r["arm_h_at_place"], cells[0], cells[1]))
    print("\ncounts:", dict(C))
    by = {}
    for r in rows:
        if r["kill"] is None:
            continue
        b = by.setdefault(r["team"], Counter())
        b["with_kill"] += 1
        for name in ("death", "shot"):
            b[name + "_blocked"] += r[name]["blocked"]
            b[name + "_base_alive"] += r[name]["base_alive"]
    print("by opponent:", {k: dict(v) for k, v in by.items()})
    json.dump(rows, open(os.path.join(HERE, "ga_rows.json"), "w"), indent=0, default=list)
    print("EXIT 0")


if __name__ == "__main__":
    main()
