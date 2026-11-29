"""Per-game, per-side features for the fluid-strategy study (posture switching, in-game typing, hitting windows, ammo).

Usage: python3 -I experiments/2026-11-29-fluid-strategy/extract_fluid.py > experiments/2026-11-29-fluid-strategy/fluid_sides.jsonl
Reads ../2026-11-29-top7-study/games_index.jsonl; every game passes the top-7 study's common.blocked() (8 scoring/verdict
maps out, tools/replay/holdout.py for both team ids) before its replay is opened. Replays live in scratch only.
One row per (game, side T) where T and its opponent O are both a top-7 team or us. Definitions (T observes O):
  vision of T at round r: core r2<=36 (from each of the 4 core tiles), builders r2<=20 (position from the decoded path),
          sentinel 32, launcher 26, gunner 13, spike 8 (fixed). An O entity alive at r is "seen" if inside any of them.
          Mines are never seen (hidden, rules-audit S_VISION MIN).
  own side of T: s_T(p) = (d_T - d_O) / D < 0 (Manhattan to core centres, D = core-to-core), as in top7 extract.py.
  near T's lines: an O spike with r2 <= 64 to a T core tile or Chebyshev <= 1 of a T conveyor/harvester alive then.
  window of T (defender): T titanium < 70 and no T gunner/sentinel with r2 <= 64 to a T core tile.
  onset: first round T's core hp drops (O hit T's core).
  wave of T: a round r with ti[r-3] - ti[r] >= 60 (T spent >= 60 net over 3 rounds).
Standard library only."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(os.path.dirname(HERE), "2026-11-29-top7-study")
sys.path.insert(0, TOP)
from common import ROOT, TOP7, US, blocked  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

VIS = {"builder_bot": 20, "sentinel": 32, "launcher": 26, "gunner": 13, "spike": 8}
TURRET = ("gunner", "sentinel")
LINE = ("conveyor", "splitter", "harvester")
OBS_TO = 120


def oth(t):
    return "B" if t == "A" else "A"


def r2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def alive(l, r):
    return l["born"] <= r and (l["died"] is None or l["died"] > r)


def pos_at(l, r):
    p = (l["x"], l["y"])
    for q in l.get("path") or ():
        if q[0] <= r:
            p = (q[1], q[2])
        else:
            break
    return p


def analyze(path):
    D = decode.decode(path, True)
    h = D["header"]
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    ctiles = {t: [(cores[t][0] + dx, cores[t][1] + dy) for dx in (0, 1) for dy in (0, 1)] for t in cores}
    cc = {t: (cores[t][0] + 0.5, cores[t][1] + 0.5) for t in cores}
    Dcc = abs(cc["A"][0] - cc["B"][0]) + abs(cc["A"][1] - cc["B"][1]) or 1
    life = [l for l in D["lifetimes"] if l["kind"] != "core"]
    rd = D["rounds"]
    N = len(rd)
    ev = D["events"]

    def s_of(p, t):
        o = oth(t)
        return ((abs(p[0] - cc[t][0]) + abs(p[1] - cc[t][1])) - (abs(p[0] - cc[o][0]) + abs(p[1] - cc[o][1]))) / Dcc

    def near_core(p, t, lim=64):
        return min(r2(p, c) for c in ctiles[t]) <= lim

    out = {}
    for T in "AB":
        O = oth(T)
        mine = [l for l in life if l["team"] == T]
        theirs = [l for l in life if l["team"] == O]
        # ---------------- in-game typing: what T sees of O by round r
        seen = {}          # O entity id -> first round seen
        seen_kind = {}
        first = {"builder_own_side": None, "spike_near": None, "turret": None, "launcher": None, "harv": None}
        spike_near_ids = set()
        b_own_side_max = 0
        for r in range(1, min(OBS_TO, N - 1) + 1):
            obs = [(c, 36) for c in ctiles[T]]
            lines = []
            for l in mine:
                if not alive(l, r):
                    continue
                k = l["kind"]
                if k in VIS:
                    obs.append((pos_at(l, r) if k == "builder_bot" else (l["x"], l["y"]), VIS[k]))
                if k in LINE:
                    lines.append((l["x"], l["y"]))
            nb = 0
            for l in theirs:
                if not alive(l, r) or l["kind"] == "mine":
                    continue
                p = pos_at(l, r) if l["kind"] == "builder_bot" else (l["x"], l["y"])
                if not any(r2(p, o) <= rr for o, rr in obs):
                    continue
                k = l["kind"]
                if l["id"] not in seen:
                    seen[l["id"]] = r
                    seen_kind[l["id"]] = k
                if k == "builder_bot" and s_of(p, T) < 0:
                    nb += 1
                    if first["builder_own_side"] is None:
                        first["builder_own_side"] = r
                if k == "spike" and (near_core(p, T) or any(cheb(p, q) <= 1 for q in lines)):
                    spike_near_ids.add(l["id"])
                    if first["spike_near"] is None:
                        first["spike_near"] = r
                if k in TURRET and first["turret"] is None:
                    first["turret"] = r
                if k == "launcher" and first["launcher"] is None:
                    first["launcher"] = r
                if k == "harvester" and first["harv"] is None:
                    first["harv"] = r
            b_own_side_max = max(b_own_side_max, nb)
            if r in (50, 80):
                cnt = {}
                for i, rr in seen.items():
                    cnt[seen_kind[i]] = cnt.get(seen_kind[i], 0) + 1
                out.setdefault(T, {})["seen%d" % r] = cnt
                out[T]["spike_near%d" % r] = len(spike_near_ids)
                out[T]["b_own_side_max%d" % r] = b_own_side_max
                out[T]["my_line_losses%d" % r] = sum(1 for l in mine if l["kind"] in LINE and l["died"] is not None
                                                     and l["died"] <= r and l["hp_last"] <= 0)
        out.setdefault(T, {})["first_seen"] = first
        # ---------------- hitting windows (T as defender)
        ti = [rd[i][T]["titanium"] for i in range(N)]
        hp = [rd[i][T]["core_hp"] for i in range(N)]
        guards = [l for l in mine if l["kind"] in TURRET and near_core((l["x"], l["y"]), T)]
        onset = next((i for i in range(1, N) if hp[i] < hp[i - 1]), None)
        win = [ti[i] < 70 and not any(alive(g, i) for g in guards) for i in range(N)]
        lo, hi = 100, min(N, 600)
        out[T]["window_frac"] = round(sum(win[lo:hi]) / max(1, hi - lo), 3) if hi > lo else None
        out[T]["onset_r"] = onset
        if onset:
            out[T]["onset_ti"] = ti[onset]
            out[T]["onset_window"] = win[onset]
            past = ti[max(1, onset - 100):onset]
            out[T]["onset_ti_pct"] = round(sum(1 for v in past if v < ti[onset]) / max(1, len(past)), 3)
            out[T]["onset_guard"] = any(alive(g, onset) for g in guards)
            out[T]["onset_ti_min10"] = min(ti[max(0, onset - 10):onset + 1])
            # did T spend a wave in the 15 rounds before the onset?
            out[T]["onset_wave15"] = any(ti[i - 3] - ti[i] >= 60 for i in range(max(3, onset - 15), onset + 1))
        waves = [i for i in range(3, min(N, 600)) if ti[i - 3] - ti[i] >= 60]
        out[T]["waves600"] = len(waves)
        out[T]["wave_rounds_frac"] = round(len(set(waves)) / max(1, min(N, 600) - 3), 3)
        # ---------------- reaction latency: first O gunner/sentinel placed r2<=100 of T's core -> T answer near own core
        th = min((l["born"] for l in theirs if l["kind"] in TURRET and near_core((l["x"], l["y"]), T, 100)), default=None)
        out[T]["threat_r"] = th
        if th is not None:
            ans = min((l["born"] for l in mine if l["kind"] in TURRET + ("spike",) and l["born"] >= th
                       and near_core((l["x"], l["y"]), T, 100)), default=None)
            out[T]["answer_lat"] = None if ans is None else ans - th
        # ---------------- ammo pool use (T as attacker)
        am = [rd[i][T]["ammo"] for i in range(N)]
        vo = [rd[i][T]["voltium"] for i in range(N)]
        shots = [rd[i][T]["shots"] for i in range(N)]
        out[T]["ammo_max"] = max(am)
        out[T]["volt_max"] = max(vo)
        sen = [l for l in mine if l["kind"] in TURRET]
        out[T]["turret_max_alive"] = max((sum(1 for l in sen if alive(l, i)) for i in range(0, N, 5)), default=0)
        # idle ammo: rounds r50..end with ammo >= 100 and no shot that round
        out[T]["idle_ammo_rounds"] = sum(1 for i in range(50, N) if am[i] >= 100 and shots[i] == 0)
        out[T]["ammo_end"] = am[-1]
        out[T]["volt_end"] = vo[-1]
        # concentration on the enemy core: distinct firing tiles at O's core tiles, rounds of core fire
        oc = set(ctiles[O])
        firers = set()
        fire_rounds = set()
        for e in ev:
            if e[1] == "fire" and e[2] == T and e[3] in TURRET and (e[6], e[7]) in oc:
                firers.add((e[4], e[5]))
                fire_rounds.add(e[0])
        out[T]["core_firers"] = len(firers)
        out[T]["core_fire_rounds"] = len(fire_rounds)
        out[T]["core_fire_first"] = min(fire_rounds) if fire_rounds else None
        out[T]["ti_series50"] = [ti[i] for i in range(0, N, 50)]
        out[T]["ti_coll200"] = rd[min(200, N - 1)][T]["titanium_collected"]
    return D["result"], N, out


def main():
    idx = [json.loads(l) for l in open(os.path.join(TOP, "games_index.jsonl"))]
    for g in idx:
        if not g.get("replay") or not os.path.isfile(g["replay"]):
            continue
        if blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
            continue
        try:
            res, N, sides = analyze(g["replay"])
        except Exception as e:  # noqa: BLE001
            sys.stderr.write("FAIL %s_%s %r\n" % (g["match_id"], g["game"], e))
            continue
        if res["winner"] != g["winner_side"] or res["turns"] != g["rounds"]:
            sys.stderr.write("MISMATCH %s_%s\n" % (g["match_id"], g["game"]))
            continue
        for t in "AB":
            me, op = g[t], g[oth(t)]
            name = lambda i: TOP7.get(i, "us" if i == US else None)  # noqa: E731
            if name(me["id"]) is None or name(op["id"]) is None:
                continue
            row = {"gid": "%s_%s" % (g["match_id"], g["game"]), "map": g["map"], "seat": t, "team": name(me["id"]),
                   "opp": name(op["id"]), "won": res["winner"] == t, "cond": res["win_condition"], "rounds": N,
                   "rated": g.get("rated")}
            row.update(sides[t])
            row["opp_side"] = {k: sides[oth(t)].get(k) for k in ("onset_r", "core_fire_first", "ti_coll200",
                                                                  "turret_max_alive", "waves600")}
            print(json.dumps(row, sort_keys=True))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
